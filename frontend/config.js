// config.js — para onde o dashboard aponta.
//
// NA VERCEL (um projeto só, sem cartão): a API vive no MESMO domínio,
// em /api/* (vercel.json reescreve /api/* para a função api/index.py).
// Por isso window.API_URL fica "" (vazio): o dashboard usa URLs
// relativas — /api/dashboard, /api/equipamentos etc. — e não depende
// de nenhuma URL externa. Não precisa trocar nada para subir.
//
// LOCAL: com o dashboard aberto de arquivo ou em localhost, o
// frontend/index.html cai para http://localhost:8000 (ou seja,
// `uvicorn app.main:app --reload` como antes).
//
// Para apontar para outra API externa, defina window.API_URL ANTES
// deste arquivo, ex.: window.API_URL = "https://sua-api.exemplo.com";
window.API_URL = window.API_URL || "";
