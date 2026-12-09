# Organizai API — Back-end

API REST desenvolvida em **Python** e **FastAPI** para gerenciamento de tarefas e compromissos com geolocalização e autenticação de usuários.

## Links em Produção
- **Aplicação Web / API:** https://organizai-v8zf.onrender.com
- **Documentação Interativa (Swagger UI):** https://organizai-v8zf.onrender.com/docs

## Estrutura do Projeto
- `main.py`: Configuração da aplicação FastAPI, rotas de autenticação, CRUD de tarefas e entrega da interface web.
- `models.py`: Modelos ORM do banco de dados (Usuários e Tarefas).
- `schemas.py`: Esquemas Pydantic para validação de entrada e saída de dados.
- `database.py`: Configuração da conexão e sessão com o banco de dados.
- `index.html`: Interface web integrada à API.
- `requirements.txt`: Dependências do projeto Python.

## Execução Local
```bash
pip install -r requirements.txt
uvicorn main:app --reload
