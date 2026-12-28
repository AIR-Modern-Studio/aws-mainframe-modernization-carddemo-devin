# CardDemo on Docker/Linux

Run from the repository root. The image uses Ubuntu 22.04, GnuCOBOL 3.1
and its Berkeley DB indexed-file handler. It does not require Hercules or z/OS.

```sh
docker build --progress=plain -t carddemo-gnucobol:local -f docker/gnucobol/Dockerfile .
docker run -it --rm carddemo-gnucobol:local
docker run --rm carddemo-gnucobol:local batch
docker run --rm carddemo-gnucobol:local test
```

## Interactive terminal

Use a terminal of at least 80 columns by 24 rows. With `-it`, the container
opens the 3270-style CardDemo sign-on (`CC00` / `COSGN00C`). Type the demo
user ID, press **Tab**, type the password, then press **Enter**:

| User ID | Password | Menu |
| --- | --- | --- |
| `USER0001` | `PASSWORD` | Main Menu (`COMEN01`) |
| `ADMIN001` | `PASSWORD` | Admin Menu (`COADM01`) |

In the Main Menu, select **1** for Account View, **3** for Credit Card List,
or **6** for Transaction List. In Account View, try account number
`00000000001`. In the Admin Menu, use **1** for User List or **91** to
switch to the Main Menu. Both menus have **90** to run the GnuCOBOL batch
suite and see its status. Use **F7/F8** or **Page Up/Page Down** to page
through lists and **F3** (PF3) or **Esc** to go back. From sign-on, **F3**
exits the container.

The terminal is a local, read-only Python curses adaptation. It reads the
repository's ASCII fixtures and demo user records from `app/jcl/DUSRSECJ.jcl`.
The symbols on the screen are the original CardDemo transaction, program,
and map names; they are not running in CICS. This image does not listen on
a TN3270 port.

To verify the terminal from the host, run the PTY smoke test (requires
`tmux`) and the fixture-parser unit tests:

```sh
bash docker/gnucobol/test-terminal.sh carddemo-gnucobol:local
docker run --rm --entrypoint python3 carddemo-gnucobol:local -B docker/gnucobol/test_ui.py
```

## Batch

Without a terminal, running the image with no arguments still runs the
batch suite. With `batch`, the runner loads the fixtures and runs `CBCUS01C`,
`CBACT01C`, `CBACT02C`, `CBACT03C`, and `CBTRN01C`. Pass one or more of
those names after `batch` to select jobs. Each run prints loader counts, job return codes
and its work directory. It stops on a load or job error. To keep the BDB
files, account outputs and per-job logs, mount an output directory:

```sh
mkdir -p carddemo-output
docker run --rm --user "$(id -u):$(id -g)" \
  -v "$PWD/carddemo-output:/output" -e CARDDEMO_OUTPUT=/output \
  carddemo-gnucobol:local batch CBCUS01C CBACT01C
```

The loader uses the original copybooks for the fixed-width records and keys.
It loads the nine ASCII fixtures (including CRLF input), pads the shorter
card cross-reference records with spaces, and preserves the zoned-decimal
sign bytes. The daily transaction file is written as 350-byte sequential
records; the initial transaction index is seeded from the single IBM037
record in `AWS.M2.CARDDEMO.DALYTRAN.PS.INIT`. The runner maps the mainframe
DD names to local paths via `DD_*`. The BDB files are not VSAM disk images.

The smoke checks verify 50 distinct records in each of the customer, account,
card and cross-reference jobs and 300 transaction records in `CBTRN01C`.
The customer and cross-reference programs each display every record twice.
`CBTRN01C` reads transactions and looks up accounts; it does not post them.
`COBDATFT` mirrors the assembler's date-format operations, and the local
`CEE3ABD` shim exits with status 12 rather than performing a z/OS abend.

## Scope and known gaps

- Eleven of the fourteen non-CICS sources build. `CBEXPORT` and `CBIMPORT`
  fail on the indexed key `EXPORT-SEQUENCE-NUM`; `CBSTM03A` fails on
  `CUSTREC.cpy`. The image reports those known failures and fails its build
  on other compilation errors.
- The additional compiled sources `CBACT04C`, `CBTRN02C`, `CBTRN03C`,
  `CBSTM03B`, `COBSWAIT`, and `CSUTLDTC` are not validated jobs in this runner.
  The `MVSWAIT` and `CEEDAYS` dependencies are not provided.
- This is not a JES/JCL runner. Job streams, GDGs, z/OS
  utilities, and online CICS/BMS/TN3270 execution are out of scope.
