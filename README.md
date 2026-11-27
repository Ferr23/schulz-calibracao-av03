# Schulz S.A. — AV04, Projeto Aplicado I

MVP acadêmico em Python e SQLite para importar relatórios MMC, calcular conformidade demonstrativa e emitir PDF. Continuação das AV02/AV03.

**Atenção:** o PDF gerado **não é um certificado de calibração oficial**. A AV01 deixou pendentes confirmação de cálculo metrológico, incerteza, rastreabilidade de padrões e numeração/autorização dos certificados.

## Uso no Ubuntu

Requer Python 3.8 ou superior.

```bash
python3 -m pip install openpyxl==3.1.5 reportlab==4.2.5
python3 07_gerador_certificado.py
```

Na janela: **Importar planilha MMC** → selecionar `Registro MMC.xlsx` → selecionar equipamento → **Gerar relatorio PDF**.

Modo terminal (útil para evidências e testes):

```bash
python3 07_gerador_certificado.py --importar "/caminho/Registro MMC.xlsx"
python3 07_gerador_certificado.py --emitir 703.1208_TESTE
python3 -m unittest discover -s testes -v
```

Arquivos gerados localmente: `schulz_calibracao.db` e `resultados/Relatorio_*.pdf`. Não publique bancos reais ou planilhas com dados de terceiros.

## Executável Windows

### Opção A: GitHub Actions

1. Coloque **o conteúdo desta pasta** na raiz de um repositório GitHub (não envie `originais/`, banco, resultados ou dados privados).
2. Abra **Actions > Compilar MVP Schulz no Windows > Run workflow**.
3. Baixe o artefato `Schulz_Calibracao_Windows` e extraia `Schulz_Calibracao.exe`.
4. Teste em Windows real: abrir GUI, importar planilha e gerar PDF.

O workflow exige permissões de Actions habilitadas e pode estar sujeito a limites de minutos da conta.

### Opção B: Windows local

Com Python instalado, execute `build_windows.bat`. O programa ficará em `dist/Schulz_Calibracao.exe`.

O EXE mantém banco e PDFs em `%LOCALAPPDATA%\Schulz_Calibracao`, no perfil Windows. Não precisa instalar Python no computador final, mas precisa ser testado nele.

## Escopo e limites

- Leitura suportada: planilha Excel com aba `Report` e cabeçalho MMC `Characteristic, Actual, Nominal, Upper Tol, Lower Tol, Deviation`.
- Importação de outros modelos do Excel Strict (por exemplo, Dispositivo de controle) ainda não implementada; entrada desconhecida é recusada.
- Nulos, erros de fórmulas e valores não numéricos são rejeitados por medição, com aviso; não são convertidos a zero.
- Valores com repetições de parâmetros são preservados; reimportação do mesmo nome de arquivo e plano é bloqueada.
- `Deviation` divergente de `Actual - Nominal` é registrado como aviso, não é usado para corrigir a origem.
- Cada medição recebe `CONFORME` / `NAO CONFORME`; o resultado geral é `REPROVADO` se qualquer medição estiver fora dos limites.
- Um mesmo plano pode conter diferentes arquivos de medição. Nesse caso, resultados são agrupados pelo código do plano; esse comportamento deve ser confirmado com a Schulz antes do uso real.
- Não inclui assinatura, procedimento, padrão, incerteza nem numeração oficial. A emissão oficial depende de dados e regras fornecidos pela Schulz.

## Estrutura

- `03_banco.sql`: esquema SQLite da AV03.
- `04_classes.py` e `05_main.py`: cópias preservadas da AV03 (histórico, não executadas na nova interface).
- `07_gerador_certificado.py`: ingestão, saneamento, JOIN, PDF e GUI.
- `DejaVuSans.ttf`: fonte livre incorporada para exibir caracteres acentuados em PDFs.
- `08_mvp_final_manual.md` / `.pdf`: documentação e manual.
- `testes/`: testes automatizados.
- `build_windows.bat` e `.github/workflows/windows-build.yml`: build Windows.

## Histórico acadêmico

Entregas AV01, AV02 e AV03 devem permanecer no repositório da equipe. Este pacote contém apenas a continuação AV04 e as cópias de referência dos fontes AV03, sem duplicar dados privados.
