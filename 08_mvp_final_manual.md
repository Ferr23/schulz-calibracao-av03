# Projeto Aplicado I — AV04

## MVP acadêmico de calibração — Schulz S.A.

**Professores:** Hugo Menezes Barra e Rodrigo Losina
**Equipe da AV01:** Raul de Matos Nunes, Gleyson Ferreira Muniz, Pedro Henrique de Freitas, Rebéca Pinheiro e Rayany Wasem
**Entrega:** 30/11/2026
**Tecnologias:** Python 3, openpyxl, SQLite, tkinter e reportlab.

## 1. Finalidade

Integrar importação automática dos resultados MMC, higienização de dados, armazenamento relacional SQLite e geração de relatório PDF em um programa simples. O objetivo didático é demonstrar o fluxo da planilha ao resultado, reduzindo digitação manual.

**Limite essencial:** os dados não bastam para produzir certificado de calibração oficial. O documento do MVP é marcado como demonstrativo; regras de decisão, incerteza, padrão de rastreabilidade, procedimento, revisão, numeração e assinatura exigem validação técnica da Schulz.

## 2. Arquitetura final

```mermaid
flowchart TD
 A[Planilha MMC - Report] --> B[ETL e checagem de campos]
 B --> C{Dados validos?}
 C -->|Nao| D[Aviso e descarte da linha]
 C -->|Sim| E[SQLite: tecnicos, equipamentos, medicoes]
 E --> F[JOIN por equipamento]
 F --> G[Classificacao demonstrativa]
 G --> H[Relatorio PDF]
```

Os relacionamentos técnicos da AV02 foram mantidos por chaves estrangeiras. Dados são inseridos por comandos SQL parametrizados. O banco é criado apenas quando não existe.

## 3. ETL e regras de limpeza

- A entrada é um `xlsx` que contém a aba `Report` com as colunas `Characteristic`, `Actual`, `Nominal`, `Upper Tol`, `Lower Tol`, `Deviation`.
- Códigos são tratados como texto, preservando o identificador `Measurement Plan`.
- Espaços duplicados são removidos de nomes e descrições; acentos são mantidos.
- Valores ausentes, `???`, `----`, `#REF!`, `#VALUE!` e outros erros não viram zero.
- A coluna `Lower Tol` da MMC costuma ser negativa. Para persistir no esquema da AV03, o sistema armazena sua magnitude em `tolerancia_negativa`.
- Uma medição só é classificada `CONFORME` se `nominal + lower_tol <= actual <= nominal + upper_tol`.
- Desvios informados pela planilha são confrontados com `Actual - Nominal`; diferenças são registradas como avisos, sem alteração silenciosa.
- Parâmetros repetidos permanecem; não são presumidos duplicatas.
- Os dados válidos são inseridos em transação. Uma importação repetida com o mesmo nome de arquivo e plano é bloqueada.
- Outros modelos de planilha não são importados automaticamente. Mensagem explica a incompatibilidade.

## 4. Como usar — manual do técnico

1. Abra `Schulz_Calibracao.exe` no Windows (ou rode `python3 07_gerador_certificado.py` no Ubuntu).
2. Clique em **Importar planilha MMC** e escolha o arquivo Excel correspondente.
3. Leia o aviso de importação. Se houver erros, revise a planilha; uma linha problemática não é considerada medição válida.
4. Selecione no campo suspenso o plano/equipamento desejado.
5. Clique em **Gerar relatorio PDF**.
6. Abra o PDF no caminho informado pelo sistema. Confira dados, resultado geral e observação de documento demonstrativo.

No Windows, os dados são gravados na pasta `%LOCALAPPDATA%\Schulz_Calibracao`. No Ubuntu, ficam na pasta do projeto. **Não compartilhe bancos ou planilhas reais em repositórios públicos.**

### 4.1 Evidencias visuais de utilizacao

**Figura 1 — Tela inicial do sistema.**

![Tela inicial do MVP Schulz](evidencias/01_tela_inicial.png)

**Figura 2 — Selecao da planilha de entrada.**

![Selecao do arquivo Excel MMC](evidencias/02_selecao_planilha.png)

**Figura 3 — Resultado REPROVADO.**

![Resultado de calibracao reprovado](evidencias/03_resultado_reprovado.png)

**Figura 4 — Resultado APROVADO.**

![Resultado de calibracao aprovado](evidencias/04_resultado_aprovado.png)

## 5. Guia de build

**Windows local:** instale Python, abra a pasta AV04 e execute `build_windows.bat`. O PyInstaller cria `dist\Schulz_Calibracao.exe`.

**GitHub Actions:** envie os arquivos de código e `.github/workflows/windows-build.yml` na raiz do repositório, abra Actions e execute manualmente o workflow. Baixe o artefato gerado e teste em computador Windows.

Em 28/11/2026, o executavel foi compilado e executado com sucesso no Windows do GitHub Actions, gerando PDFs para os cenarios APROVADO e REPROVADO. A operacao manual da interface grafica e a importacao de planilhas pelo EXE ainda precisam de homologacao em Windows.

## 6. Plano de testes e evidências

| Caso | Entrada | Resultado esperado |
|---|---|---|
| T01 | `Actual=103`, nominal 100, tolerância ±5 | CONFORME |
| T02 | `Actual=108`, nominal 100, tolerância ±5 | NAO CONFORME |
| T03 | `Actual=95`, nominal 100, tolerância ±5 | CONFORME (limite) |
| T04 | `Actual` com `#REF!` | Linha rejeitada com aviso |
| T05 | `Actual` em branco | Não converter para 0 |
| T06 | Reimportar mesmo arquivo/plano | Impedir duplicação |
| T07 | Arquivo de estrutura incompatível | Mensagem de rejeição |
| T08 | `Registro MMC.xlsx` recebido | Importar e consultar as medições |
| T09 | PDF por equipamento | JOIN com técnico e status geral |
| T10 | Executável em Windows | GUI, importação e PDF sem Python instalado |

**Resultados realizados:** os testes unitarios foram aprovados; a planilha Registro MMC importou 28 medicoes e sinalizou 3 divergencias. O relatorio demonstrativo foi REPROVADO. Um equipamento ficticio adicional gerou resultado APROVADO. Em 28/11/2026, o GitHub Actions executou o EXE em Windows e confirmou a geracao dos dois PDFs. O teste manual da interface Windows permanece pendente.

**Evidencia do teste Windows (28/11/2026):** https://github.com/Ferr23/schulz-calibracao-av03/actions/runs/46166704352

## 7. Conclusões

O MVP demonstrou a integração de Excel, saneamento, banco SQLite e emissão de resultados em PDF. A ferramenta reduz trabalho manual e explicita inconsistências identificadas. O principal limite é metrológico: antes de uso operacional pela Schulz, é necessário confirmar os critérios de aceitação, as fórmulas e os campos/documentos oficiais de calibração. O executável Windows também exige verificação no sistema de destino.
