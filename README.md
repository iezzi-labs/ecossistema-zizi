Ecossistema IEZZI.IA — Núcleo Zizi

​Repositório público de artefatos técnicos, documentação histórica e reprodutibilidade computacional do Núcleo Zizi (Ecossistema IEZZI.IA), vinculado ao preprint Zizi: uma IA que organiza o estudo sem estudar pelo estudante.

​Estrutura do repositório
​simulacao_secao_3_3/: pacote reprodutível de verificação numérica das Equações (1)–(12) da Seção 3.3 (simular_secao_3_3.ipynb, requirements.txt e auditoria_secao_3_3.json).
​Ambiente validado em 15 dez. 2026: Python 3.13.18, CVXPY 1.6.7, solver HiGHS 1.16.1 (status: optimal).
​prompts/: instruções de sistema do núcleo (system_prompt.txt). (Nota: caso este arquivo contenha lógica proprietária futura, recomenda-se mantê-lo em repositório privado separado.)
​docs/origem/: registro histórico do trabalho acadêmico de 1º semestre (UFRN) que originou a arquitetura atual do ecossistema, preservado para rastreabilidade e transparência de autoria.

​LICENSE: aviso de Todos os direitos reservados com exceção limitada exclusivamente para verificação acadêmica local da Seção 3.3.
​Como reproduzir a simulação da Seção 3.3
pip install -r simulacao_secao_3_3/requirements.txt

Em seguida, execute todas as células de simulacao_secao_3_3/simular_secao_3_3.ipynb (localmente ou no Google Colab) e compare a saída JSON com simulacao_secao_3_3/auditoria_secao_3_3.json.

​Licença e direitos autorais
​Copyright (c) 2026 Rodrigo Iezzi. Todos os direitos reservados.
​Este repositório e seus conteúdos — incluindo códigos, scripts, notebooks, prompts e documentos — são protegidos por direitos autorais. Não é permitido uso comercial, modificação, criação de obras derivadas, sublicenciamento ou redistribuição (no todo ou em parte) sem autorização prévia e expressa por escrito do titular.

​Exceção exclusiva para verificação acadêmica: é concedida permissão limitada apenas para visualizar o conteúdo e executar localmente os scripts da pasta simulacao_secao_3_3/ com a finalidade exclusiva de auditoria científica, conferência e reprodução dos resultados numéricos apresentados no preprint associado. Consulte o arquivo LICENSE para os termos completos.
