# Local Switchboard

A small local HTTP message inbox, inspired by the reliability needs of live communications. It uses only Python's standard library and stores the latest 100 messages in memory.

## Run it

Install Docker Desktop (or Docker Engine with the Compose plugin), then run:

```sh
docker compose up --build --wait
```

The service binds to `127.0.0.1:8080` on your laptop. Check its health with:

```sh
curl -i http://127.0.0.1:8080/healthz
```

A healthy response is HTTP `200` with `{"status": "ok"}`. `docker compose ps` shows the container health state. In Windows PowerShell, you can use `Invoke-RestMethod http://127.0.0.1:8080/healthz`.

Stop the service with `docker compose stop`.

## Try the inbox

```sh
curl -i -X POST http://127.0.0.1:8080/messages \
  -H 'Content-Type: application/json' \
  -d '{"message":"call connected"}'

curl http://127.0.0.1:8080/messages
```

In Windows PowerShell, create a message with `Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8080/messages -ContentType 'application/json' -Body '{"message":"call connected"}'`.

Messages are in memory, so a restart clears the inbox. The API accepts non-empty text up to 1,000 characters and keeps only the latest 100 messages.

## How it runs

Compose probes `/healthz` over HTTP from inside the container. The startup command waits for that probe to pass. Docker's `unless-stopped` policy restarts the container after a process exit. A failed probe alone only changes the reported health state. [Docker restart policies](https://docs.docker.com/engine/containers/start-containers-automatically/)

The container runs as a non-root user with a read-only root filesystem and rotates its logs. The app bounds incoming body size and closes connections after five seconds of socket inactivity so an idle client cannot hold a request thread indefinitely.

## Check the code

```sh
python -m unittest discover -s tests -v
```

## Small runbook

- Check `docker compose ps` and `docker compose logs --tail=100 switchboard` first. If Compose reports `healthy` but clients cannot connect, try `/healthz` from the host to check the published port.
- If it stays `unhealthy` while still running, review the logs before running `docker compose restart switchboard`. This single instance is briefly unavailable during a restart.
- I would alert after one minute of failed host-side `/healthz` probes because that signals a sustained loss of access from the laptop.

## What I would change

I would store the inbox in SQLite on a persistent volume so accepted messages survive a container restart.
