# DoE ns-3 Testbed

## Run with Docker

From the repository root, build and start the web app and its ns-3 runtime:

```sh
docker compose up --build
```

Open <http://127.0.0.1:8000>. To use a different local port, set `APP_PORT`
before starting Compose:

```sh
APP_PORT=8080 docker compose up --build
```

The image compiles only the ns-3 modules needed by this testbed, along with
the Python bindings. It includes the FastAPI server and TShark used by
simulation analysis. Simulation outputs are stored in Docker volumes and
survive container recreation. Stop the app with `docker compose down`; add
`-v` only when you also want to remove those saved outputs.
