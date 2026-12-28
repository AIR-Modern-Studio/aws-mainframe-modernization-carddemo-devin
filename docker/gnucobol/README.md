# Guia técnico: CardDemo com GnuCOBOL no Docker

Este container faz parte da branch alternativa de demonstração e não deve ser integrado à `main`. O [README principal da branch](../../README.md) descreve os pré-requisitos, os controles do terminal e a situação de cada um dos 14 fontes COBOL sem CICS. Execute os comandos abaixo na raiz do repositório.

## Construir e executar

```bash
docker build -t carddemo-gnucobol:local -f docker/gnucobol/Dockerfile .
docker run -it --rm carddemo-gnucobol:local
docker run --rm carddemo-gnucobol:local batch
docker run --rm carddemo-gnucobol:local test
```

- **Terminal:** use pelo menos **80 × 24**. Na tela `CC00` / `COSGN00C`, digite `USER0001` (menu `COMEN01`) ou `ADMIN001` (menu `COADM01`), pressione **Tab**, digite `PASSWORD` e pressione **Enter**. A opção **90** de ambos os menus executa a suíte batch. **F7/F8** percorrem listas e **F3** volta ou, na tela de login, sai.
- **Batch:** executa `CBCUS01C`, `CBACT01C`, `CBACT02C`, `CBACT03C` e `CBTRN01C`, na ordem. Também é possível selecionar jobs, por exemplo com `batch CBCUS01C CBACT01C`. Sem terminal e sem argumentos, o container também executa a suíte batch.
- **Teste:** verifica a carga dos arquivos, as saídas, os códigos de retorno e casos de erro; termina com `Batch smoke checks passed` quando passa.

Para preservar os arquivos e logs, indique um diretório gravável no container com `CARDDEMO_OUTPUT`:

```bash
mkdir -p out
docker run --rm --user "$(id -u):$(id -g)" \
  -v "$PWD/out:/out" -e CARDDEMO_OUTPUT=/out \
  carddemo-gnucobol:local batch
```

Cada execução cria um subdiretório `out/carddemo.*` no host. O inventário de módulos e um exemplo de execução direta com `cobcrun` estão no [README principal](../../README.md#inventário-os-14-fontes-cobol-sem-cics).

## Dados, compatibilidade e testes do terminal

- A imagem usa Ubuntu 22.04, GnuCOBOL 3.1 e Berkeley DB. O loader usa os copybooks originais para o tamanho dos registros e as chaves, aceita arquivos ASCII com CRLF, preenche com espaços os registros mais curtos de referência cruzada e preserva os sinais dos campos decimais zonados.
- O runner grava as transações diárias como registros sequenciais de 350 bytes, cria o índice inicial de transações com o registro IBM037 de `AWS.M2.CARDDEMO.DALYTRAN.PS.INIT` e mapeia os nomes DD para caminhos locais por meio de `DD_*`. Os arquivos BDB não são imagens VSAM.
- O teste batch confere 50 chaves distintas nos arquivos de clientes, contas, cartões e referências cruzadas e 300 transações diárias. As rotinas de clientes e referências cruzadas exibem cada registro duas vezes. `COBDATFT` implementa as operações de formato de data do utilitário assembler; no lugar de um abend do z/OS, `CEE3ABD` encerra com código 12.
- A interface em Python/curses lê os dados de demonstração ASCII e os usuários de `app/jcl/DUSRSECJ.jcl`. É somente leitura e usa os nomes das telas originais, mas não executa CICS, BMS ou TN3270. JES/JCL, GDGs e utilitários do z/OS também não são executados pelo container.

Para testar a navegação em um pseudoterminal (requer `tmux` no host) e o leitor de dados dentro do container:

```bash
bash docker/gnucobol/test-terminal.sh carddemo-gnucobol:local
docker run --rm --entrypoint python3 carddemo-gnucobol:local -B docker/gnucobol/test_ui.py
```
