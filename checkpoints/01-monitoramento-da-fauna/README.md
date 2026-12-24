# Checkpoint 01 - Monitoramento da Fauna

- **Enunciado:** [checkpoint_monitoramento_fauna.md](checkpoint_monitoramento_fauna.md)
- **Script da análise:** [analise_fauna.py](analise_fauna.py)
- **Base de dados:** [dataset_monitoramento_fauna.json](dataset_monitoramento_fauna.json)
- **Relatório gerado:** [relatorio_monitoramento_fauna.md](relatorio_monitoramento_fauna.md)

---

## O que foi feito

Neste checkpoint, desenvolvi o script [analise_fauna.py](analise_fauna.py) para ler os 5.000 registros sintéticos das 12 câmeras automáticas de um parque nacional de Cerrado (período de 01/05/2026 a 30/05/2026), tratar os dados brutos e gerar automaticamente o relatório [relatorio_monitoramento_fauna.md](relatorio_monitoramento_fauna.md) respondendo aos 5 desafios principais.

## Como funciona o script (passo a passo)

1. **Carregamento e limpeza (`load_data`):**
   - Lê `dataset_monitoramento_fauna.json` com `pandas`.
   - Converte `data_hora_inicio` para `datetime` e extrai a hora de cada registro.
   - Remove os sufixos `" °C"` e `"%"` de temperatura e umidade e converte para número (mantendo valores ausentes como nulos com `errors="coerce"`).
   - Mapeia cada câmera (`CAM01` a `CAM12`) para sua área ecológica (`Cerrado aberto`, `Mata de galeria` ou `Veredas e áreas úmidas`).
   - Agrupa os registros por período do dia (`Madrugada`, `Manhã`, `Tarde`, `Noite`) e por faixa de umidade (`Baixa`, `Média`, `Alta`).
2. **Análise e geração do relatório (`build_report`):**
   - **Desafio 1 (Capivaras):** calcula a média de indivíduos por registro e compara registros solitários vs. em grupo.
   - **Desafio 2 (Atividade ao longo do dia):** seleciona as 3 espécies mais registradas e compara os horários de pico.
   - **Desafio 3 (Umidade e anfíbios):** calcula a proporção de registros de anfíbios por faixa de umidade (desconsiderando nulos).
   - **Desafio 4 (Câmeras prioritárias):** ranqueia as câmeras por volume de registros e variedade de espécies.
   - **Desafio 5 (Onça-pintada):** identifica câmeras, áreas e períodos de maior ocorrência para apoiar o próximo monitoramento.
3. **Escrita final:** grava o texto completo em `relatorio_monitoramento_fauna.md`.

## Quando e como executar

Execute sempre que quiser reproduzir a análise do zero ou após alterar o script/dataset. A partir da raiz do repositório (com a `.venv` ativada):

```bash
python checkpoints/01-monitoramento-da-fauna/analise_fauna.py
```

Ao final, o terminal exibe o caminho onde `relatorio_monitoramento_fauna.md` foi salvo.
