from collections import Counter
from contextlib import closing
from pathlib import Path
import sqlite3
import os
import sys
from prefect import flow, task, get_run_logger
from prefect.runtime import flow_run
from prefect.cache_policies import NO_CACHE
from documentos import preparar, processar

@task(retries=2,retry_delay_seconds=3,cache_policy=NO_CACHE)
def listar(base):
    preparar(base)
    return sorted(p for p in (base/'entrada').iterdir() if p.suffix.lower()=='.pdf')

@task(retries=2,retry_delay_seconds=3,cache_policy=NO_CACHE)
def tratar(base,arquivo,run):
    marcador = base/'simular-falha'
    if marcador.exists():
        marcador.unlink()
        raise OSError('Falha transitória simulada para demonstrar retry')
    estado = processar(base,arquivo,run)
    get_run_logger().info('%s → %s',arquivo.name,estado)
    return estado

@task(retries=2,retry_delay_seconds=3,cache_policy=NO_CACHE)
def registrar(base,run,contagem):
    with closing(sqlite3.connect(base/'dados.db',timeout=20)) as db, db:
        db.execute('INSERT OR REPLACE INTO lotes(id,novos,repetidos,revisao,erros) VALUES (?,?,?,?,?)',
                   (run,*(contagem[k] for k in ['Classificado','Repetido','Revisão','Quarentena'])))

@flow(name='docflux')
def pipeline(pasta='data'):
    base = Path(pasta)
    run = str(flow_run.id)
    contagem = Counter()
    for pdf in listar(base):
        contagem[tratar(base,pdf,run)] += 1
    registrar(base,run,contagem)
    get_run_logger().info('Resumo do lote %s',dict(contagem))
    return dict(contagem)

if __name__=='__main__':
    if '--servir' in sys.argv:
        import time
        import logging
        intervalo = max(5, int(os.getenv('INTERVALO','30')))
        while True:
            try:
                pipeline()
            except Exception:
                logging.exception('Lote interrompido. Nova execução após o intervalo.')
            time.sleep(intervalo)
    else:
        pipeline()
