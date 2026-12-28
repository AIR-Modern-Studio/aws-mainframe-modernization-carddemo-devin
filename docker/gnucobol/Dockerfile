FROM ubuntu:22.04

RUN apt-get update \
    && apt-get install -y --no-install-recommends gnucobol3 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/carddemo
COPY app/cbl app/cbl
COPY app/cpy app/cpy
COPY app/data/ASCII app/data/ASCII
COPY app/data/EBCDIC/AWS.M2.CARDDEMO.DALYTRAN.PS.INIT app/data/EBCDIC/
COPY docker/gnucobol/build.sh docker/gnucobol/*.cob docker/gnucobol/load-file.cob.in docker/gnucobol/

RUN bash docker/gnucobol/build.sh

RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 ncurses-term \
    && rm -rf /var/lib/apt/lists/*
COPY app/jcl/DUSRSECJ.jcl app/jcl/
COPY docker/gnucobol/entrypoint.sh docker/gnucobol/run-batch.sh docker/gnucobol/test-batch.sh docker/gnucobol/*.py docker/gnucobol/

ENV COB_LIBRARY_PATH=/opt/carddemo/bin LC_ALL=C
ENTRYPOINT ["bash", "/opt/carddemo/docker/gnucobol/entrypoint.sh"]
