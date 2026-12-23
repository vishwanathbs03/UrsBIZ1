"""Optional Linux rehearsal only. Always create and remove a private, loopback-only cluster."""
from contextlib import contextmanager, closing
from pathlib import Path
import os
import secrets
import socket
import subprocess
import sys
import tempfile


@contextmanager
def private_cluster(bin_dir):
    if not sys.platform.startswith("linux") or os.geteuid() == 0:
        raise RuntimeError("Use a non-root Linux account for the optional PostgreSQL rehearsal.")
    if any(k.startswith("PG") for k in os.environ):
        raise RuntimeError("Use a clean shell without PostgreSQL connection settings.")
    import psycopg2
    bin_dir = Path(bin_dir).resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="ubx-", dir="/tmp") as tmp:
        base = Path(tmp)
        data = base / "data"
        password = secrets.token_hex(24)
        pw = base / "pw"
        pw.write_text(password + "\n", encoding="ascii")
        pw.chmod(0o600)
        env = {k: os.environ[k] for k in ("PATH", "LD_LIBRARY_PATH") if k in os.environ}
        env.update(HOME=tmp, LANG="C", TMPDIR=tmp)

        def run(command, *args):
            subprocess.run([str(bin_dir / command), "-D", str(data), *args], check=True,
                           cwd=tmp, env=env, stdout=subprocess.DEVNULL)

        run("initdb", "-U", "demo", "--no-locale", "-E", "UTF8",
            "--auth=scram-sha-256", "--pwfile", str(pw))
        pw.unlink()
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        opts = f"-h 127.0.0.1 -p {port} -c unix_socket_directories= -c fsync=on -c synchronous_commit=on"
        try:
            try:
                run("pg_ctl", "-w", "-l", str(base / "server.log"), "-o", opts, "start")
            except subprocess.CalledProcessError:
                print((base / "server.log").read_text()[-900:], file=sys.stderr)
                raise
            config = dict(host="127.0.0.1", hostaddr="127.0.0.1", port=port, dbname="postgres", user="demo", password=password,
                          options="-c search_path=public -c statement_timeout=15000", connect_timeout=5)
            with closing(psycopg2.connect(**config)) as con, con.cursor() as cur:
                cur.execute("SELECT current_setting('data_directory'), current_setting('listen_addresses'), "
                            "current_setting('server_version'), current_setting('fsync')")
                folder, addresses, version, sync = cur.fetchone()
                if Path(folder).resolve() != data or addresses != "127.0.0.1" or sync != "on":
                    raise RuntimeError("Unexpected server configuration")
            yield config, "PostgreSQL " + version
        finally:
            if (data / "postmaster.pid").exists():
                run("pg_ctl", "-w", "-m", "fast", "stop")
