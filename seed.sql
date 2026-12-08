-- Inventário de TI — dados fictícios (empresa brasileira fictícia: "Metalúrgica São José LTDA")
-- Rode depois de schema.sql: psql "$DATABASE_URL" -f seed.sql
-- Para datas de garantia relativas a hoje (demo dos alertas), prefira: python seed.py

INSERT INTO setores (nome, descricao, responsavel) VALUES
  ('TI', 'Tecnologia da Informação', 'Ana Souza'),
  ('Financeiro', 'Financeiro e Contabilidade', 'Mariana Lima'),
  ('RH', 'Recursos Humanos', 'Fernanda Costa'),
  ('Comercial', 'Vendas e Comercial', 'Pedro Almeida'),
  ('Operações', 'Produção e Operações', 'João Pereira')
ON CONFLICT (nome) DO NOTHING;

INSERT INTO usuarios (nome, email, cargo, setor_id) VALUES
  ('Ana Souza', 'ana.souza@empresa.com.br', 'Analista de Suporte N1', (SELECT id FROM setores WHERE nome='TI')),
  ('Carlos Mendes', 'carlos.mendes@empresa.com.br', 'Técnico de TI', (SELECT id FROM setores WHERE nome='TI')),
  ('Mariana Lima', 'mariana.lima@empresa.com.br', 'Analista Financeiro', (SELECT id FROM setores WHERE nome='Financeiro')),
  ('João Pereira', 'joao.pereira@empresa.com.br', 'Supervisor de Operações', (SELECT id FROM setores WHERE nome='Operações')),
  ('Fernanda Costa', 'fernanda.costa@empresa.com.br', 'Analista de RH', (SELECT id FROM setores WHERE nome='RH')),
  ('Pedro Almeida', 'pedro.almeida@empresa.com.br', 'Vendedor', (SELECT id FROM setores WHERE nome='Comercial'))
ON CONFLICT (email) DO NOTHING;

INSERT INTO equipamentos (tipo, marca, modelo, numero_patrimonio, serial, usuario_id, setor_id, status, data_compra, garantia_ate, valor_compra, observacoes) VALUES
  ('notebook','Dell','Latitude 3440','TI-0001','DL3440BR001',(SELECT id FROM usuarios WHERE email='ana.souza@empresa.com.br'),(SELECT id FROM setores WHERE nome='TI'),'em_uso','2024-03-10','2027-03-10',4899.90,'Notebook da analista de suporte'),
  ('notebook','Lenovo','ThinkPad E14','TI-0002','LNVE14BR002',(SELECT id FROM usuarios WHERE email='carlos.mendes@empresa.com.br'),(SELECT id FROM setores WHERE nome='TI'),'em_uso','2024-05-22','2027-05-22',5299.00,NULL),
  ('monitor','Samsung','Smart Monitor M5 27"','TI-0003','SMM527BR003',NULL,(SELECT id FROM setores WHERE nome='TI'),'estoque','2024-06-15','2026-12-20',1299.00,'Reserva — garantia vencendo'),
  ('monitor','LG','UltraWide 29"','TI-0004','LGUW29BR004',(SELECT id FROM usuarios WHERE email='mariana.lima@empresa.com.br'),(SELECT id FROM setores WHERE nome='Financeiro'),'em_uso','2023-11-08','2026-12-28',1599.90,NULL),
  ('pc','HP','ProDesk 400 G7','TI-0005','HPPD400BR005',(SELECT id FROM usuarios WHERE email='joao.pereira@empresa.com.br'),(SELECT id FROM setores WHERE nome='Operações'),'em_uso','2023-08-01','2026-12-15',3499.00,'Garantia vencida — avaliar renovação'),
  ('impressora','HP','LaserJet Pro M404','TI-0006','HPLJ404BR006',NULL,(SELECT id FROM setores WHERE nome='TI'),'em_uso','2023-02-14','2026-12-31',1899.00,'Impressora do setor de TI'),
  ('celular','Samsung','Galaxy A54','TI-0007','SMGA54BR007',(SELECT id FROM usuarios WHERE email='pedro.almeida@empresa.com.br'),(SELECT id FROM setores WHERE nome='Comercial'),'em_uso','2024-01-20','2027-01-20',1799.00,'Celular corporativo'),
  ('notebook','Dell','Vostro 3520','TI-0008','DLV3520BR008',NULL,(SELECT id FROM setores WHERE nome='TI'),'manutencao','2023-09-12','2026-12-10',3999.00,'Em manutenção — troca de SSD'),
  ('servidor','Dell','PowerEdge T150','TI-0010','DLPET150BR010',NULL,(SELECT id FROM setores WHERE nome='TI'),'em_uso','2023-05-30','2028-05-30',12999.00,'Servidor de arquivos'),
  ('pc','Lenovo','ThinkCentre M70s','TI-0013','LNVM70SBR013',(SELECT id FROM usuarios WHERE email='fernanda.costa@empresa.com.br'),(SELECT id FROM setores WHERE nome='RH'),'em_uso','2024-08-25','2027-08-25',4199.00,NULL)
ON CONFLICT (numero_patrimonio) DO NOTHING;

INSERT INTO movimentacoes (equipamento_id, tipo, origem_setor_id, destino_setor_id, usuario_responsavel_id, motivo) VALUES
  ((SELECT id FROM equipamentos WHERE numero_patrimonio='TI-0001'),'entrada',NULL,(SELECT id FROM setores WHERE nome='TI'),(SELECT id FROM usuarios WHERE email='ana.souza@empresa.com.br'),'Compra — novo colaborador'),
  ((SELECT id FROM equipamentos WHERE numero_patrimonio='TI-0004'),'transferencia',(SELECT id FROM setores WHERE nome='TI'),(SELECT id FROM setores WHERE nome='Financeiro'),(SELECT id FROM usuarios WHERE email='ana.souza@empresa.com.br'),'Monitor realocado para o Financeiro'),
  ((SELECT id FROM equipamentos WHERE numero_patrimonio='TI-0008'),'entrada',NULL,(SELECT id FROM setores WHERE nome='TI'),(SELECT id FROM usuarios WHERE email='carlos.mendes@empresa.com.br'),'Enviado para manutenção — troca de SSD');

INSERT INTO manutencoes (equipamento_id, tipo, descricao, custo, data_inicio, data_fim, status, tecnico_responsavel) VALUES
  ((SELECT id FROM equipamentos WHERE numero_patrimonio='TI-0008'),'corretiva','Troca de SSD 256GB por SSD 512GB',349.90,'2026-12-05',NULL,'em_andamento','Carlos Mendes'),
  ((SELECT id FROM equipamentos WHERE numero_patrimonio='TI-0006'),'preventiva','Limpeza interna e troca de toner',189.00,'2026-11-20','2026-11-20','concluida','Carlos Mendes');
