# CardDemo no Docker — terminal e batch

Esta branch alternativa (`devin/1798466436-gnucobol-docker-batch`) é exclusiva para demonstração e **não deve ser integrada à `main`**. Ela executa o batch COBOL no Linux com GnuCOBOL e Berkeley DB (BDB) para os arquivos indexados. O terminal interativo em estilo 3270 é uma adaptação local dos fluxos do CardDemo, sem depender de z/OS, CICS TS ou Hercules. A interface é somente leitura e não oferece um servidor TN3270.

## Preparar o ambiente

É necessário ter o Docker instalado e em execução. Para o modo interativo, use um terminal com pelo menos **80 colunas × 24 linhas**. Na raiz do repositório, use a branch alternativa e construa a imagem:

```bash
git switch devin/1798466436-gnucobol-docker-batch
git pull --ff-only
docker build -t carddemo-gnucobol:local -f docker/gnucobol/Dockerfile .
```

Se a branch ainda não estiver disponível localmente, execute `git fetch origin` antes de trocar de branch.

## Abrir o terminal interativo

```bash
docker run -it --rm carddemo-gnucobol:local
```

O `-it` abre a tela de login `CC00` / `COSGN00C`. Digite um usuário de demonstração, pressione **Tab** para ir até a senha, digite `PASSWORD` e pressione **Enter**.

| Usuário | Senha | Menu |
| --- | --- | --- |
| `USER0001` | `PASSWORD` | Menu principal (`COMEN01`) |
| `ADMIN001` | `PASSWORD` | Menu administrativo (`COADM01`) |

Digite o número da opção e pressione **Enter**:

| Menu | Opção | Ação |
| --- | --- | --- |
| Principal | **1** | Consultar uma conta e o cliente associado. Experimente a conta `00000000001`. |
| Principal | **3** | Listar cartões de crédito. |
| Principal | **6** | Listar transações. |
| Administrativo | **1** | Listar usuários de demonstração. |
| Administrativo | **91** | Abrir o menu principal. |
| Ambos | **90** | Executar a suíte batch de GnuCOBOL e consultar seu status. |

**F7** volta uma página, **F8** avança e **F3** volta à tela anterior. Na tela de login, **F3** fecha o terminal. Sem `-it` e sem um modo explícito, o container roda o batch e termina; não abre uma tela interativa.

## Executar o batch

Para rodar **todos os cinco jobs validados**, sem abrir a interface:

```bash
docker run --rm carddemo-gnucobol:local batch
```

O runner carrega os dados de demonstração, executa os jobs em sequência e imprime suas contagens e códigos de retorno (`rc=0` indica sucesso). Para rodar apenas alguns, informe os nomes depois de `batch`:

```bash
docker run --rm carddemo-gnucobol:local batch CBCUS01C CBACT01C
```

### Guardar logs e arquivos gerados no host

Sem um volume, os arquivos são removidos com o container. Para preservar os logs, os arquivos indexados e as saídas dos jobs em `out/carddemo.*`:

```bash
mkdir -p out
docker run --rm --user "$(id -u):$(id -g)" \
  -v "$PWD/out:/out" -e CARDDEMO_OUTPUT=/out \
  carddemo-gnucobol:local batch
```

### Verificar a instalação

```bash
docker run --rm carddemo-gnucobol:local test
```

O teste inclui a carga dos dados, a execução dos cinco jobs, a conferência das contagens e casos de erro. A última linha esperada é `Batch smoke checks passed`.

### Inventário: os 14 fontes COBOL sem CICS

A imagem compila **11 dos 14 fontes**. O comando `batch` executa apenas os cinco validados; não executa automaticamente os demais.

| Programa | Situação no Docker |
| --- | --- |
| `CBCUS01C` | Validado; lista clientes. |
| `CBACT01C` | Validado; lê contas e gera arquivos de saída. |
| `CBACT02C` | Validado; lista cartões. |
| `CBACT03C` | Validado; lista referências de cartão, cliente e conta. |
| `CBTRN01C` | Validado; lê transações e consulta contas, sem contabilizar transações. |
| `CBACT04C` | Compilado; o fluxo de cálculo de juros requer parâmetros e arquivos específicos. |
| `CBTRN02C` | Compilado; o fluxo de contabilização requer configuração de arquivos e não foi validado. |
| `CBTRN03C` | Compilado; o relatório requer arquivos e parâmetros de data e não foi validado. |
| `CBSTM03B` | Compilado; subprograma que recebe uma área de parâmetros do chamador. |
| `COBSWAIT` | Compilado; depende de `MVSWAIT`, não fornecido. |
| `CSUTLDTC` | Compilado; subprograma que depende de `CEEDAYS`, não fornecido. |
| `CBEXPORT` | Não compila: chave `EXPORT-SEQUENCE-NUM` não resolvida. |
| `CBIMPORT` | Não compila: chave `EXPORT-SEQUENCE-NUM` não resolvida. |
| `CBSTM03A` | Não compila: erros no copybook `CUSTREC.cpy`. |

Os 11 módulos compilados ficam em `/opt/carddemo/bin/` como arquivos `.so`. Para chamar um módulo sem o runner, use `cobcrun` e prepare seus arquivos, variáveis `DD_*` e parâmetros. Exemplo com o módulo validado `CBCUS01C`, incluindo a carga do arquivo de clientes:

```bash
docker run --rm --entrypoint bash carddemo-gnucobol:local -ec '
  work=$(mktemp -d)
  DD_INPUTFILE=/opt/carddemo/app/data/ASCII/custdata.txt \
    DD_OUTPUTFILE="$work/CUSTFILE" /opt/carddemo/bin/load-CUSTFILE
  DD_CUSTFILE="$work/CUSTFILE" cobcrun CBCUS01C > "$work/CBCUS01C.log"
  tail -n 1 "$work/CBCUS01C.log"
'
```

Isso não substitui os JCLs do mainframe nem garante a execução dos seis módulos não validados. Consulte o [guia técnico do container](docker/gnucobol/README.md) para detalhes sobre os dados e testes do terminal. Para a instalação original no mainframe, consulte o [README da `main`](https://github.com/AIR-Modern-Studio/aws-mainframe-modernization-carddemo-devin/blob/main/README.md).
