[English](README.md) | **Português (BR)** | [Español](README.es.md)

# Roadmap OS

Aplicação web instalável para organizar estudos de desenvolvimento de software e cibersegurança. O frontend original foi preservado e integrado a um backend Flask com autenticação, banco de dados e armazenamento privado por usuário.

## Demonstração online

**https://matheuzsb.pythonanywhere.com**

> Este é um ambiente de demonstração em um plano gratuito de hospedagem, então pode ficar temporariamente indisponível. O cadastro é aberto a qualquer pessoa: não use uma senha real nem dados pessoais.

## Capturas de tela

<p>
  <img src="docs/screenshots/login.png" alt="Tela de login" width="48%">
  <img src="docs/screenshots/register.png" alt="Tela de cadastro" width="48%">
</p>
<p>
  <img src="docs/screenshots/workspace.png" alt="Workspace com rotina diária e roadmap de 12 meses" width="48%">
  <img src="docs/screenshots/tasks.png" alt="Tela de gerenciamento de tarefas" width="48%">
</p>

## Funcionalidades

- Roadmap de 12 meses, rotina diária e acompanhamento de progresso.
- Agenda, diário de estudos, notas, projetos e certificações.
- Laboratório de perguntas, missões práticas, metodologia de pentest e referências.
- Cadastro, login e logout com sessão protegida.
- Senhas armazenadas como hash scrypt (nunca em texto puro).
- Estado do roadmap persistido no SQLite e isolado por conta.
- API autenticada para carregar e salvar o estado, protegida por CSRF.
- Limite de 10 tentativas de login por endereço de origem a cada 15 minutos, com identificador do IP armazenado em hash.
- Exportação e importação de cópia de segurança em JSON.
- Migração automática do progresso antigo do `localStorage` para a primeira conta autenticada.
- PWA instalável; o service worker armazena somente ícones públicos e nunca armazena páginas autenticadas ou respostas da API.
- Gerenciamento adicional de tarefas com autorização por proprietário.

## Tecnologias

- **Backend:** Python e Flask 3.
- **Autenticação e sessões:** Flask-Login, com hash de senha pelo Werkzeug (scrypt).
- **Formulários e proteção CSRF:** Flask-WTF (`CSRFProtect`), com email-validator para validar e-mails.
- **Banco de dados:** SQLite por meio do Flask-SQLAlchemy (SQLAlchemy 2); configurável por `DATABASE_URL`.
- **Frontend:** HTML, CSS e JavaScript, servidos como templates e arquivos estáticos do Flask.
- **PWA:** web app manifest e service worker.
- **Testes:** pytest.
- **Hospedagem:** a demonstração online roda no PythonAnywhere (WSGI); Gunicorn atrás de um proxy HTTPS está documentado para hospedagem própria.

## Decisões técnicas

- **Hash de senha com scrypt.** Senhas nunca são guardadas em texto puro; apenas o hash é salvo.
- **Isolamento de dados por conta.** Cada conta tem sua própria linha em `user_states`, identificada por `user_id`, e o progresso de uma conta nunca é retornado para outra.
- **Proteção CSRF na API autenticada.** A API de estado só aceita requisições com um token válido.
- **Entrada da API restrita.** A API aceita apenas os campos de estado usados pelo roadmap e limita o tamanho de cada atualização.
- **Cookies reforçados.** Os cookies de sessão e de "lembrar de mim" são `HttpOnly` e `SameSite=Lax`, a flag `Secure` é controlada por `COOKIE_SECURE`, e as sessões duram 12 horas.
- **Limite de tentativas de login com IP em hash.** Tentativas de força bruta são desaceleradas, e o endereço IP original não é armazenado.
- **Service worker que nunca guarda dados privados.** Só os ícones públicos entram no cache, então páginas autenticadas e respostas da API não podem ser servidas do cache para a pessoa errada.
- **Segredos fora do código.** `SECRET_KEY` vem do ambiente (o app se recusa a iniciar sem ela), o `.env` é ignorado pelo Git e o `.env.example` documenta as variáveis.
- **Cópia local para quedas de conexão.** Alterações feitas offline ficam no armazenamento local do usuário e sincronizam quando a conexão volta; o banco do servidor continua sendo a fonte principal.

## Requisitos

- Python 3.12 ou superior.
- pip e ambiente virtual.
- Navegador moderno.

## Executar localmente no Linux

Na pasta do projeto:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt

# Gere uma chave e grave-a em .env (faça isso apenas uma vez).
python -c 'import secrets; from pathlib import Path; Path(".env").write_text("SECRET_KEY=" + secrets.token_urlsafe(48) + "\nCOOKIE_SECURE=false\nDATABASE_URL=sqlite:///roadmap.db\n")'

# Carregue as variáveis e inicie.
set -a
source .env
set +a
python run.py
```

Abra `http://127.0.0.1:5000`.

O banco SQLite é criado automaticamente em `instance/roadmap.db`. Essa pasta é ignorada pelo Git porque contém dados privados dos usuários.

## Testes

Com o ambiente virtual ativado:

```bash
pytest -q
```

Os testes cobrem autenticação, hash de senha, CRUD, isolamento de tarefas, isolamento do estado do roadmap, validação da API, limite de tentativas de login, rotas PWA e proteção CSRF.

## Segurança e publicação

- Não publique o servidor de desenvolvimento Flask diretamente na internet.
- Em produção, use Gunicorn atrás de um proxy HTTPS: `gunicorn --bind 127.0.0.1:8000 run:app`.
- Configure uma `SECRET_KEY` forte e exclusiva por ambiente. Mantenha o arquivo `.env` fora do Git e carregue-o no shell antes de iniciar o processo.
- Configure `COOKIE_SECURE=true` somente quando o site estiver servido por HTTPS.
- Configure `DATABASE_URL` para o banco de produção se não for usar SQLite.
- Faça backups regulares do banco e proteja os arquivos de backup.
- Não publique `instance/`, `.env` ou bancos de dados no GitHub.
- O service worker não armazena `/workspace`, `/api/state`, `/login` nem qualquer resposta privada.
- A demonstração online roda no PythonAnywhere, com `SECRET_KEY` e `COOKIE_SECURE=true` carregados de um arquivo `.env` fora do Git.

## PWA e modo offline

A aplicação pode ser instalada pelo navegador. O service worker mantém apenas os ícones estáticos em cache. O roadmap e a sincronização de dados dependem do servidor e de uma sessão autenticada. Se a conexão cair enquanto a tela já estiver aberta, as alterações são preservadas no armazenamento local daquele usuário e tentam sincronizar quando a conexão voltar. Não há promessa de abrir o espaço privado após fechar e recarregar o navegador sem conexão.

## Estrutura

```text
app/
  __init__.py
  models.py
  routes.py
  static/
    icon-192.png
    icon-512.png
    manifest.webmanifest
    sw.js
  templates/
    dashboard.html
    edit_task.html
    login.html
    register.html
    roadmap.html
docs/
  screenshots/
tests/
  test_app.py
instance/             # criado em execução; não versionar
run.py
requirements.txt
```

## Dados e privacidade

Cada conta possui uma linha própria em `user_states`, identificada por `user_id`. A API aceita somente os campos de estado utilizados pelo roadmap e limita o corpo de cada atualização. O progresso de uma conta não é retornado para outra conta.

O armazenamento local é usado como cópia temporária por usuário e como suporte a uma interrupção de conexão. O banco de dados do servidor é a fonte principal quando está disponível.

## Observação sobre geração de questões

O gerador dinâmico original dependia de uma API disponível apenas no ambiente Claude. Essa integração externa não faz parte desta instalação; as questões e os laboratórios já presentes continuam disponíveis.

## Licença

Distribuído sob a [Licença MIT](LICENSE).
