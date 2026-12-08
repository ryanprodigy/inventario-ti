// config.js — para onde o dashboard aponta.
//
// COMO APONTAR PARA A API EM PRODUÇÃO:
//   1. Faça o deploy da API no Render (veja o README, seção
//      "Como deixar funcional online (portfólio)") e copie a URL,
//      por exemplo: https://inventario-ti-api.onrender.com
//   2. Troque a linha abaixo por essa URL (sem barra no final).
//   3. Faça o deploy do frontend na Vercel apontando para a pasta frontend/.
//
// Local (sem trocar nada): o dashboard continua usando http://localhost:8000,
// ou seja, `uvicorn app.main:app --reload` como antes.
window.API_URL = window.API_URL || "http://localhost:8000";
