# 🤖 Automatizador de Labs Vocareum (AWS re/Start)

Este é um robô criado para fazer por você o trabalho repetitivo de abrir dezenas de laboratórios na plataforma Canvas/Vocareum, iniciá-los e, após um tempo aguardando, submetê-los. 

Ele foi desenhado para ser **extremamente simples de usar**, mesmo que você não seja um programador! Basta seguir o passo a passo abaixo.

---

## 🛠️ Passo 1: O que você precisa instalar no PC

Para que o robô funcione, o seu computador precisa entender a linguagem Python.

1. **Baixe e Instale o Python:** Acesse [python.org/downloads](https://www.python.org/downloads/) e instale a versão mais recente. 
   *(⚠️ IMPORTANTE: Durante a instalação no Windows, marque a caixinha **"Add Python a.exe to PATH"** ou **"Add Python to PATH"** no rodapé antes de clicar em `Install Now`).*
2. **Abra o Terminal:** Na pasta onde você baixou os arquivos deste robô, clique com o botão direito numa área vazia e escolha "Abrir no Terminal" (ou digite `cmd` na barra de endereços do topo da pasta e dê Enter).
3. **Instale as engrenagens do robô:** No terminal preto que abrir, digite o primeiro comando abaixo e aperte Enter. Depois que ele carregar, faça o segundo comando:
   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```
   *Isso vai baixar a inteligência do robô e o navegador invisível exclusivo que ele usa para clicar nas coisas.*

---

## ⚙️ Passo 2: Configurando o Robô (Arquivo `.env`)

Na pasta do robô, deve existir um arquivo chamado `.env` (se não existir, renomeie o `.env.example` para `.env` ou crie um no Bloco de Notas).

Abra o arquivo `.env` e cole/edite a configuração conforme o modelo abaixo:

```env
# URL EXATA para a página "Notas" do seu portal AWS re/Start no Canvas.
GRADES_URL="https://awsrestart.instructure.com/courses/4286/grades"

# Pasta onde o robô vai salvar o seu login e sessão. Deixe "./perfil_bot" para usar um navegador isolado (assim você pode usar seu Chrome normal sem bloqueios).
DIR_PASTA_NAVEGADOR="./perfil_bot"

# Quantos laboratórios o robô vai abrir simultaneamente na Fase 1.
# Recomendado: 10 (se colocar muito alto, a internet pode engasgar).
SEMAPHORE_LIMIT=10

# QUANTOS MINUTOS o robô vai ficar esperando entre clicar em "Start Lab" e clicar em "Submit". 
# Recomendado pela AWS para o Boot ficar pronto: 3
WAIT_AFTER_START_MINUTES=3
```

---

## 🚀 Passo 3: Rodando a Automação

Com tudo configurado, abra o seu terminal na pasta do projeto e escolha o seu modo de rodar:

### 🧪 Modo de Teste Seguro (Recomendado para a primeira vez)
Vai executar a automação inteira, mas **somente nos 5 primeiros laboratórios** da página, para você ver de perto a mágica acontecendo e confirmar que está tudo ok.
```bash
python mainTeste.py
```

### 🏎️ Modo Completo (Padrão)
Vai ler a página de notas e automatizar absolutamente TODOS os laboratórios elegíveis da matéria de uma só vez (podendo abrir 70 abas dependendo do curso).
```bash
python main.py
```

---

## 🧠 Como o cérebro do Robô funciona (Passo a Passo)

Quando você der `Enter` no terminal para iniciar, não feche o terminal. Apenas responda ao login e observe.

1. **Acesso:** Ele abre uma aba e entra na URL do Canvas. Caso ele encontre uma tela de login para e-mail/senha, o robô vai pausar por até 5 minutos esperando pacientemente **você** digitar os seus dados.
2. **Fase 1 (Abertura):** Após validar as notas, ele enxerga todos os laboratórios. Ele abre as abas secretamente, clica em "Carregar Lab em nova janela", pega diretamente o link cobiçado do *Vocareum* e elimina as "abas de rastro", deixando na sua tela apenas os laboratórios finais.
3. **Fase 2 (Start Lab):** Após abrir dezenas de laboratórios, ele percorre aba por aba (em fila indiana) caçando diferentes variações do botão **Start Lab**, espancando qualquer aviso bloqueador para conseguir iniciar sua máquina da AWS.
4. **Fase 3 (Temporizador):** O robô vai cruzar os braços na FASE 3 e esperar religiosamente a quantidade de minutos que você determinou lá atrás na configuração `WAIT_AFTER_START_MINUTES`.
5. **Fase 4 (Submit Lab):** Após acordar da espera, ele passa de tela em tela de novo. O robô ativamente rasga (esconde e fecha) dezenas de popups de sumário da AWS que estiverem tampando a sua tela, escaneia até achar o botão de **Submit**, clica de forma contundente nele, espera até 15 segundos para surgir a caixinha de aviso final e clica em **Yes/OK**.
6. **Missão Cumprida:** Diferente de outros scripts, ele se recusa a fechar as abas. Ele entra em animação suspensa no final só para que você veja a mensagem verdinha *Grade Submitted* de cada uma delas, validando suas pontuações.

*Para liberar RAM e desligar o robô após a Fase 4 terminar, basta apertar `Ctrl + C` no terminal em que ele está rodando e em seguida fechar a aba de Chrome feita por ele!*
