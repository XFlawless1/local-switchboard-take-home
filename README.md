# Local Switchboard

A small local HTTP message inbox, inspired by the reliability needs of live communications. It uses only Python's standard library and stores the latest 100 messages in memory.

## Run it

Install Docker Desktop (or Docker Engine with the Compose plugin), then run:

```sh
docker compose up --build -d
```

The service binds to `127.0.0.1:8080` on your laptop. Check its health with:

```sh
curl -i http://localhost:8080/healthz
```

A healthy response is HTTP `200` with `{"status":"ok"}`. `docker compose ps` also shows the container health state. Compose restarts the container after a process exit.

In Windows PowerShell, the health check can also be run with `Invoke-RestMethod http://localhost:8080/healthz`.

## Try the inbox

```sh
curl -i -X POST http://localhost:8080/messages \
  -H 'Content-Type: application/json' \
  -d '{"message":"call connected"}'

curl http://localhost:8080/messages
```

In Windows PowerShell, create a message with `Invoke-RestMethod -Method Post -Uri http://localhost:8080/messages -ContentType 'application/json' -Body '{"message":"call connected"}'`.

Messages are in memory, so a restart clears the inbox. The API accepts non-empty text up to 1,000 characters and keeps only the latest 100 messages.

## Check the code

```sh
python -m unittest discover -s tests -v
```

## Small runbook

- If the health state is `unhealthy`, inspect `docker compose logs --tail=100 switchboard`.
- If the process exited, Compose restarts it. To force a restart while investigating, run `docker compose restart switchboard`.
- I would alert if the health check stays unhealthy for a minute: that means clients cannot reliably reach the service, even if its process is still running.

## What I would change

For anything beyond a local prototype, I would replace the in-memory inbox with durable storage and add request authentication before exposing it beyond the laptop.
