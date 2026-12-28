# CardDemo batch on Docker/Linux

Run from the repository root. The image uses Ubuntu 22.04, GnuCOBOL 3.1
and its Berkeley DB indexed-file handler. It does not require Hercules or z/OS.

```sh
docker build --progress=plain -t carddemo-gnucobol:local -f docker/gnucobol/Dockerfile .
docker run --rm carddemo-gnucobol:local
docker run --rm --entrypoint bash carddemo-gnucobol:local docker/gnucobol/test-batch.sh
```

By default, the runner loads the fixtures and runs `CBCUS01C`, `CBACT01C`,
`CBACT02C`, `CBACT03C`, and `CBTRN01C`. Pass one or more of those names after
the image name to select jobs. Each run prints loader counts, job return codes
and its work directory. It stops on a load or job error. To keep the BDB
files, account outputs and per-job logs, mount an output directory:

```sh
mkdir -p carddemo-output
docker run --rm --user "$(id -u):$(id -g)" \
  -v "$PWD/carddemo-output:/output" -e CARDDEMO_OUTPUT=/output \
  carddemo-gnucobol:local CBCUS01C CBACT01C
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
- This is a batch demo, not a JES/JCL runner. Job streams, GDGs, z/OS
  utilities, and online CICS/BMS/TN3270 execution are out of scope.
