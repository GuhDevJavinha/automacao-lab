import asyncio
import re
import sys
import os
from dotenv import load_dotenv

load_dotenv()  # Carrega as variáveis do arquivo .env para o os.environ

from playwright.async_api import async_playwright, Playwright, BrowserContext, Page, TimeoutError as PlaywrightTimeoutError

# O tamanho do lote de laboratórios que serão abertos juntos vem do arquivo .env (padrão 10).
SEMAPHORE_LIMIT = int(os.getenv("SEMAPHORE_LIMIT", 10))
WAIT_AFTER_START_MINUTES = int(os.getenv("WAIT_AFTER_START_MINUTES", 3))

# Esta função apenas entra no Canvas e carrega a aba do Lab (Vocareum), retornando a Page criada.
async def open_vocareum_page(context: BrowserContext, sem: asyncio.Semaphore, lab_url: str):
    async with sem:
        page = await context.new_page()
        try:
            print(f"[{lab_url}] Acessando aba do Canvas e aguardando...")
            await page.goto(lab_url, wait_until="networkidle")
            
            # Sleep garantido para aguardar o render do React
            await asyncio.sleep(5)
            
            button_carregar = None
            btn_main = page.locator("a, button, input[type='submit']").filter(has_text=re.compile(r'Carregar|Load', re.IGNORECASE))
            if await btn_main.count() > 0:
                button_carregar = btn_main.first
            else:
                for frame in page.frames:
                    btn_frame = frame.locator("a, button, input[type='submit']").filter(has_text=re.compile(r'Carregar|Load', re.IGNORECASE))
                    if await btn_frame.count() > 0:
                        button_carregar = btn_frame.first
                        break
            
            if not button_carregar:
                print(f"[{lab_url}] Botão de carregar lab não encontrado nesta página. Pista: Pode estar oculto ou não carregar a tempo.")
                await page.close()
                return None

            print(f"[{lab_url}] Botão encontrado! Clicando para abrir o Vocareum...")
            
            # ATENÇÃO: Nunca usar `context.expect_page()` concorrentemente, pois ele é global e rouba as referências
            # das outras abas. O correto ao trabalhar em simultâneo é usar `page.expect_popup()`
            async with page.expect_popup() as new_page_info:
                await button_carregar.click()
            
            vocareum_page = await new_page_info.value
            await vocareum_page.wait_for_load_state("domcontentloaded")
            
            # Autoclear modais se aparecerem nativos no vocareum (ex: alerts normais do navegador)
            vocareum_page.on("dialog", lambda dialog: asyncio.create_task(dialog.accept()))
            
            # Fechamos a auxiliar do Canvas
            await page.close()
            return vocareum_page
            
        except Exception as e:
            print(f"[{lab_url}] Erro ao abrir lab e redirecionar: {e}")
            try:
                await page.close()
            except:
                pass
            return None


async def run(playwright: Playwright, user_data_dir: str):
    print(f"Iniciando contexto do navegador com perfil: {user_data_dir}")
    try:
        context = await playwright.chromium.launch_persistent_context(
            user_data_dir=user_data_dir,
            channel="chrome",
            headless=False,
            args=["--start-maximized"],
            no_viewport=True
        )
    except Exception as e:
        print(f"Erro ao iniciar o navegador. Verifique se o Chrome não está rodando.\nDetalhes do erro:\n{e}")
        return

    main_page = await context.new_page()
    grades_url = os.getenv("GRADES_URL", "")
    print(f"Acessando url base: {grades_url}")
    
    await main_page.goto(grades_url)
    
    print("Verificando acesso. Se aparecer a tela de login da AWS/Canvas, por favor faça o login!")
    print("O script vai aguardar até 5 minutos para você fazer isso.")
    try:
        await main_page.wait_for_url("**/grades*", timeout=300000)
    except PlaywrightTimeoutError:
        print("Tempo limite aguardando a página de notas esgotado. Verifique se o login funcionou devidamente.")
        return
        
    await main_page.wait_for_load_state("domcontentloaded")
    
    # Capturar todos os links interativos
    lab_links_locators = main_page.locator("a").filter(has_text=re.compile(r'LAB', re.IGNORECASE))
    count = await lab_links_locators.count()
    
    lab_urls = []
    for i in range(count):
        href = await lab_links_locators.nth(i).get_attribute("href")
        if href:
            if href.startswith("/"):
                href = "https://awsrestart.instructure.com" + href
            if href not in lab_urls:
                lab_urls.append(href)
    
    print(f"\nEncontrados {len(lab_urls)} links oficiais de laboratórios na página de notas.")
    
    # ----- LIMITANDO PARA MODO TESTE (APENAS 5 LABS) -----
    lab_urls = lab_urls[:5]
    print(f"-> ATENÇÃO ESTE É O MODO DE TESTE: O script fará apenas os primeiros {len(lab_urls)} labs da página.\n")
    
    # O usuário pediu processamento em lotes 
    batch_size = SEMAPHORE_LIMIT 
    sem = asyncio.Semaphore(batch_size)
    
    all_valid_pages = []
    
    # =========================================================================
    # FASE 1: ABRIR TODOS OS LABS EM ABAS (VOCAREUM)
    # =========================================================================
    print("\n" + "="*50)
    print(" FASE 1: ABERTURA DOS LABS (VOCAREUM) ".center(50, '='))
    print("="*50)
    
    for i in range(0, len(lab_urls), batch_size):
        batch_urls = lab_urls[i:i+batch_size]
        lote_num = (i // batch_size) + 1
        total_lotes = (len(lab_urls) + batch_size - 1) // batch_size
        
        print(f"\n>> LOTE {lote_num} DE {total_lotes} | Abrindo URLs {i+1} a {min(i+batch_size, len(lab_urls))}...")
        
        # Abrir todas as abas do Vocareum concorrentemente neste lote
        tasks = [asyncio.create_task(open_vocareum_page(context, sem, url)) for url in batch_urls]
        opened_pages = await asyncio.gather(*tasks)
        
        # Filtra as que abriram o Vocareum corretamente
        valid_pages = [p for p in opened_pages if p is not None]
        all_valid_pages.extend(valid_pages)
        
        print(f" -> Lote {lote_num} abriu {len(valid_pages)} abas. Total de abas engatilhadas: {len(all_valid_pages)}")
        
    if not all_valid_pages:
        print("Nenhuma aba do Vocareum foi aberta com sucesso. Encerrando automação.")
        return


    # =========================================================================
    # FASE 2: INICIAR (START LAB) UM POR UM
    # =========================================================================
    print("\n" + "="*50)
    print(" FASE 2: START LAB ".center(50, '='))
    print("="*50)
    print(f"Iniciando lab um por um nas {len(all_valid_pages)} abas com sleep entre interações...")
    
    for idx, vp in enumerate(all_valid_pages, 1):
        try:
            # Trazer a aba para frente permite que engines javascript mais pesadas rodem devidamente e o timer ande.
            await vp.bring_to_front()
            
            # Pedido pelo usuário: sleep de 2 segundos para dar tempo do Vocareum internalizar na aba em foco
            await asyncio.sleep(2)
            
            # Usa locator unificado permitindo a engine do Playwright pesquisar continuamente (incluindo o novo ID #startawslab reportado)
            start_btn = vp.locator("#launchclabsbtn, #startawslab, div[onclick*='StartLabs'], div[onclick*='startawslab'], .vmp-idebutton:has-text('Start Lab'), div.vocbtn-status:has-text('Start Lab'), button:has-text('Start Lab')").first
            
            try:
                # Aguarda ativamente o botão surgir e remove a checagem falha imediata count()==0
                await start_btn.wait_for(state="visible", timeout=15000)
                await start_btn.click()
                print(f" [{idx}/{len(all_valid_pages)}] Clicado em 'Start Lab'.")
            except PlaywrightTimeoutError:
                print(f" [{idx}/{len(all_valid_pages)}] Botão 'Start Lab' não apareceu no limite de tempo (Já iniciado ou carregamento lento).")
                
                # -- INÍCIO DOS LOGS DE DEBUG --
                try:
                    page_url = vp.url
                    page_title = await vp.title()
                    body_text = await vp.locator("body").inner_text()
                    body_snippet = body_text[:200].replace('\n', ' ')
                    print(f"    -> [LOG DETALHADO] A aba travou em:")
                    print(f"    -> URL: {page_url}")
                    print(f"    -> Título: {page_title}")
                    print(f"    -> Início do texto na tela: {body_snippet}...")
                except Exception as log_e:
                    print(f"    -> Não foi possível extrair logs adicionais dessa aba: {log_e}")
                # -- FIM DOS LOGS DE DEBUG --
                
        except Exception as e:
            print(f" [{idx}/{len(all_valid_pages)}] Erro interno ao tentar 'Start Lab' ({str(e)[:50]}).")
            
        # Conforme instrução: sleep de 1 segundo intermitente em um loop de cliques start
        await asyncio.sleep(1)


    # =========================================================================
    # FASE 3: WAIT FIXO
    # =========================================================================
    print("\n" + "="*50)
    print(f" FASE 3: ESPERA DE {WAIT_AFTER_START_MINUTES} MINUTOS ".center(50, '='))
    print("="*50)
    await asyncio.sleep(WAIT_AFTER_START_MINUTES * 60)


    # =========================================================================
    # FASE 4: SUBMIT UM POR UM
    # =========================================================================
    print("\n" + "="*50)
    print(" FASE 4: SUBMIT LAB ".center(50, '='))
    print("="*50)
    print(f"Submetendo lab um por um nas {len(all_valid_pages)} abas...")
    
    for idx, vp in enumerate(all_valid_pages, 1):
        try:
            await vp.bring_to_front()
            
            # 1. Fechar o modal de Start Lab/AWS Console se ele estiver obstruindo a tela
            try:
                # Se o botão de X (close) do modal estiver aberto da fase 2, fecha para desobstruir o Submit
                aws_modal_close = vp.locator("#modal-table-report-aws button.close, div.modal-header button.close").first
                if await aws_modal_close.is_visible(timeout=2000):
                    await aws_modal_close.click(force=True)
                    await asyncio.sleep(1) # Aguarda animação de fade out
            except Exception:
                pass
            
            # 2. Um locator unificado poderoso priorizando o ID do submit
            submit_btn = vp.locator("#btn-submitasn, #lisubmit, div[onclick*='confirmSubmitAsnBtn'], div.btn:has-text('Submit'), button:has-text('Submit')").first
            
            try:
                # Aguarda até 15s pro submit surgir
                await submit_btn.wait_for(state="attached", timeout=15000)
                # Usa force=True para garantir o clique caso um restício de modal transparente cubra o botão
                await submit_btn.click(force=True)
                print(f" [{idx}/{len(all_valid_pages)}] Clicado em 'Submit'.")
                
                # Clica na confirmação modal que aparece depois do Submit
                try:
                    # Acha o botão da bootbox ou vocbtn action e espera ser atachado no DOM
                    confirm_btn = vp.locator(".bootbox .modal-footer a, .bootbox .modal-footer button, a.vocbtn-action").filter(has_text=re.compile(r'Yes|OK|Confirm', re.IGNORECASE)).first
                    await confirm_btn.wait_for(state="attached", timeout=15000)
                    # Dorme 1 segundo pro modal terminar de fazer fadeIn e aplica o clique bruto
                    await asyncio.sleep(1)
                    await confirm_btn.click(force=True)
                    print(f" [{idx}/{len(all_valid_pages)}] Confirmação ('Yes') do Submit clicada com sucesso.")
                except Exception as ce:
                    str_ce = str(ce).splitlines()[0][:80] if str(ce) else "Erro desconhecido"
                    print(f" [{idx}/{len(all_valid_pages)}] Aviso: Falha na confirmação (Yes) -> {str_ce}")
            except Exception as se:
                str_se = str(se).splitlines()[0][:80] if str(se) else "Erro desconhecido"
                print(f" [{idx}/{len(all_valid_pages)}] Botão 'Submit' não encontrado -> {str_se}")
                
        except Exception as e:
            str_e = str(e).splitlines()[0][:80] if str(e) else "Erro desconhecido"
            print(f" [{idx}/{len(all_valid_pages)}] Erro ao finalizar lab -> {str_e}")
            
        # Conforme instrução: sleep de 1 segundo
        await asyncio.sleep(1)


    print("\n============================================================")
    print(" TODOS OS LABS FORAM PROCESSADOS! AUTOMAÇÃO CONCLUÍDA! ")
    print("============================================================")
    print("Conforme solicitado, não fecharemos as abas nem o navegador. O script")
    print("ficará bloqueado (travado propositalmente) para manter a janela rodando.")
    print("Se quiser interromper e sair, basta apertar 'Ctrl + C' aqui no terminal.\n")


async def main():
    print("="*60)
    print(" AUTOMATIZADOR DE LABS VOCAREUM (FLUXO LINEAR) ".center(60, "="))
    print("="*60)
    
    if len(sys.argv) > 1:
        user_dir = sys.argv[1]
    else:
        user_dir = os.getenv("DIR_PASTA_NAVEGADOR", "")
    
    if not user_dir:
        print("Caminho de pasta Chrome inválido. Encerrando.")
        return

    # Usamos o playwright async para manter todas as funçoes
    async with async_playwright() as p:
        await run(p, user_dir)
        # Event() block permanente para deixar Playwright em modo interativo eterno (não fechando nada)
        await asyncio.Event().wait()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nScript encerrado manualmente pelo usuário. Bye!")
