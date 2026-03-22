1. Análise de Intenção
Você precisa de um Script de Automação Concorrente. O objetivo é realizar o "batch processing" (processamento em lote) de tarefas repetitivas em uma plataforma de educação. O desafio técnico é a gestão de memória (limitar abas) e o tratamento de eventos assíncronos (esperar 5 minutos em uma aba sem parar as outras).

2. Refinamento Estruturado (Prompt de Alta Performance)
Persona:
Você é um Expert em Automação com Python e Playwright (Async). Sua especialidade é criar scripts robustos que gerenciam fluxos complexos de navegação em múltiplas abas, utilizando asyncio para alta performance e persistent_context para manter sessões de usuário.

Contexto:
O usuário possui um projeto de automação para o portal AWS Canvas/Vocareum. Ele já está logado no navegador e deseja processar todos os itens marcados como "LAB" na página de notas. O fluxo envolve três níveis de profundidade: Lista de Notas -> Página de Transição do Lab -> Ambiente Vocareum. Como o usuário é um desenvolvedor focado em ferramentas de produtividade (OmniCast), o código deve ser limpo, modular e bem documentado.

Tarefa:
Escreva um script Python usando Playwright Async que execute os seguintes passos:

Configuração de Sessão: Utilize launch_persistent_context apontando para um caminho de exemplo (ex: C:\Users\Nome\AppData\Local\Google\Chrome\User Data).

Gestão de Concorrência: Implemente um asyncio.Semaphore(limit=5) para garantir que apenas 5 laboratórios sejam processados simultaneamente, evitando sobrecarga de RAM.

Filtragem Dinâmica: Na URL https://awsrestart.instructure.com/courses/4286/grades, capture todos os links cujo texto contenha "LAB".

Navegação em Árvore:

Para cada link, abra uma nova aba.

Clique no botão "Carregar [ID]-Lab".

Identifique a nova aba aberta pelo domínio labs.vocareum.com.

Feche a aba anterior (Canvas) imediatamente após a nova carregar para economizar recursos.

Lógica Interna do Lab:

Verificação: Se o botão "Start Lab" não estiver visível em 10 segundos, encerre essa tarefa e pule para a próxima.

Execução: Se visível, clique em "Start Lab" -> Aguarde 5 minutos (asyncio.sleep(300)) -> Clique em "Submit".

Confirmação: Implemente um listener ou busca por botões de confirmação (como "OK", "Yes" ou "Confirm") que possam aparecer após o Submit.

Finalização: Clique em "End Lab" e feche a aba.

Restrições/Formatos:

Use Try/Except em cada etapa crítica para que o erro em um lab não interrompa os outros.

Utilize page.wait_for_selector com timeouts razoáveis.

Forneça instruções claras de como o usuário deve configurar o user_data_dir no Windows e Linux.