-- Inventário de TI — schema PostgreSQL
-- Rode: psql "$DATABASE_URL" -f schema.sql
-- Compatível com PostgreSQL 14+. O mesmo modelo existe em app/models.py (SQLAlchemy),
-- que é usado pelo seed.py e pela API (e também funciona em SQLite).

CREATE TABLE IF NOT EXISTS setores (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(100) NOT NULL UNIQUE,
    descricao TEXT,
    responsavel VARCHAR(150),
    criado_em TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS usuarios (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(150) NOT NULL,
    email VARCHAR(200) NOT NULL UNIQUE,
    cargo VARCHAR(100),
    setor_id INTEGER REFERENCES setores(id) ON DELETE SET NULL,
    ativo BOOLEAN NOT NULL DEFAULT TRUE,
    criado_em TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS equipamentos (
    id SERIAL PRIMARY KEY,
    tipo VARCHAR(30) NOT NULL
        CHECK (tipo IN ('pc','notebook','monitor','impressora','celular','tablet','servidor','periferico','outro')),
    marca VARCHAR(100) NOT NULL,
    modelo VARCHAR(150) NOT NULL,
    numero_patrimonio VARCHAR(50) NOT NULL UNIQUE,
    serial VARCHAR(100) UNIQUE,
    usuario_id INTEGER REFERENCES usuarios(id) ON DELETE SET NULL,
    setor_id INTEGER REFERENCES setores(id) ON DELETE SET NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'estoque'
        CHECK (status IN ('em_uso','estoque','manutencao','baixado')),
    data_compra DATE,
    garantia_ate DATE,
    valor_compra NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (valor_compra >= 0),
    observacoes TEXT,
    criado_em TIMESTAMP NOT NULL DEFAULT NOW(),
    atualizado_em TIMESTAMP NOT NULL DEFAULT NOW(),
    CHECK (garantia_ate IS NULL OR data_compra IS NULL OR garantia_ate >= data_compra)
);

CREATE TABLE IF NOT EXISTS movimentacoes (
    id SERIAL PRIMARY KEY,
    equipamento_id INTEGER NOT NULL REFERENCES equipamentos(id) ON DELETE RESTRICT,
    tipo VARCHAR(20) NOT NULL
        CHECK (tipo IN ('entrada','transferencia','emprestimo','devolucao','baixa')),
    origem_setor_id INTEGER REFERENCES setores(id) ON DELETE SET NULL,
    destino_setor_id INTEGER REFERENCES setores(id) ON DELETE SET NULL,
    usuario_responsavel_id INTEGER REFERENCES usuarios(id) ON DELETE SET NULL,
    data TIMESTAMP NOT NULL DEFAULT NOW(),
    motivo VARCHAR(200),
    observacoes TEXT
);

CREATE TABLE IF NOT EXISTS manutencoes (
    id SERIAL PRIMARY KEY,
    equipamento_id INTEGER NOT NULL REFERENCES equipamentos(id) ON DELETE RESTRICT,
    tipo VARCHAR(20) NOT NULL
        CHECK (tipo IN ('preventiva','corretiva','upgrade')),
    descricao TEXT NOT NULL,
    custo NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (custo >= 0),
    data_inicio DATE NOT NULL,
    data_fim DATE,
    status VARCHAR(20) NOT NULL DEFAULT 'aberta'
        CHECK (status IN ('aberta','em_andamento','concluida','cancelada')),
    tecnico_responsavel VARCHAR(150),
    criado_em TIMESTAMP NOT NULL DEFAULT NOW(),
    CHECK (data_fim IS NULL OR data_fim >= data_inicio)
);

-- Índices: as buscas mais comuns do dia a dia do suporte.
CREATE INDEX IF NOT EXISTS idx_equip_patrimonio ON equipamentos (numero_patrimonio);
CREATE INDEX IF NOT EXISTS idx_equip_serial ON equipamentos (serial);
CREATE INDEX IF NOT EXISTS idx_equip_status ON equipamentos (status);
CREATE INDEX IF NOT EXISTS idx_equip_setor ON equipamentos (setor_id);
CREATE INDEX IF NOT EXISTS idx_equip_tipo ON equipamentos (tipo);
CREATE INDEX IF NOT EXISTS idx_equip_garantia ON equipamentos (garantia_ate);
CREATE INDEX IF NOT EXISTS idx_equip_usuario ON equipamentos (usuario_id);
CREATE INDEX IF NOT EXISTS idx_mov_equipamento ON movimentacoes (equipamento_id);
CREATE INDEX IF NOT EXISTS idx_mov_data ON movimentacoes (data);
CREATE INDEX IF NOT EXISTS idx_man_equipamento ON manutencoes (equipamento_id);
CREATE INDEX IF NOT EXISTS idx_man_status ON manutencoes (status);
CREATE INDEX IF NOT EXISTS idx_usuarios_setor ON usuarios (setor_id);

-- ------------------------------------------------------------------ views
-- As queries do dashboard prontas no banco: a API e os relatórios usam
-- essas views em vez de repetir JOINs e agregações em todo lugar.
-- (No SQLite, as views funcionam com a mesma sintaxe; CURRENT_DATE também.)

-- Totais por status (base do gráfico do dashboard)
CREATE OR REPLACE VIEW vw_dashboard_status AS
SELECT status, COUNT(*) AS total, COALESCE(SUM(valor_compra), 0) AS valor_total
FROM equipamentos GROUP BY status ORDER BY total DESC;

-- Valor do patrimônio e quantidade por setor
CREATE OR REPLACE VIEW vw_valor_por_setor AS
SELECT s.nome AS setor, COUNT(e.id) AS total_equipamentos,
       COALESCE(SUM(e.valor_compra), 0) AS valor_total
FROM setores s LEFT JOIN equipamentos e ON e.setor_id = s.id
GROUP BY s.nome ORDER BY valor_total DESC;

-- Garantias vencidas ou vencendo em 30 dias (não baixados)
CREATE OR REPLACE VIEW vw_garantias_vencendo AS
SELECT e.numero_patrimonio, e.tipo, e.marca, e.modelo, e.status,
       e.garantia_ate, (e.garantia_ate - CURRENT_DATE) AS dias_restantes
FROM equipamentos e
WHERE e.garantia_ate IS NOT NULL AND e.garantia_ate <= CURRENT_DATE + INTERVAL '30 days'
  AND e.status <> 'baixado'
ORDER BY e.garantia_ate;

-- Equipamentos em uso sem responsável — um dos alertas da automação diária
CREATE OR REPLACE VIEW vw_sem_responsavel AS
SELECT e.numero_patrimonio, e.tipo, e.marca, e.modelo, s.nome AS setor, e.criado_em
FROM equipamentos e LEFT JOIN setores s ON s.id = e.setor_id
WHERE e.status = 'em_uso' AND e.usuario_id IS NULL;

-- Custo de manutenção por equipamento (para priorizar substituições)
CREATE OR REPLACE VIEW vw_custo_manutencao_por_equipamento AS
SELECT e.numero_patrimonio, e.marca, e.modelo,
       COUNT(m.id) AS total_manutencoes, COALESCE(SUM(m.custo), 0) AS custo_total
FROM equipamentos e LEFT JOIN manutencoes m ON m.equipamento_id = e.id
GROUP BY e.numero_patrimonio, e.marca, e.modelo
ORDER BY custo_total DESC;
