# MCP IPAM

Server MCP HTTP in sola lettura per phpIPAM. Espone `Cerca_su_IPAM`, ricerca e dettagli di subnet, VLAN, domini L2 e sezioni, utilizzo subnet, `get_network_facts` e `ipam_search_ip`. Le chiamate usano GET, TLS verificato e timeout di 20 secondi. Nessuna funzione di scrittura IPAM è esposta.

Gli ID VLAN richiesti dai tool sono ID interni phpIPAM; `facts.vlan_id` è invece il numero VLAN. `ipam_search_ip` cerca IPv4 da /32 a /8 per default; non esegue SSH o query RIPE.

## Deploy con Dockhand

1. Aggiungere il repository Git a Dockhand e creare uno stack Git usando il branch desiderato e `docker-compose.yml`. Il server Docker deve raggiungere l'API phpIPAM e il registry dell'immagine base; configurare la CA aziendale nel trust store dell'immagine se necessario.
2. Nelle variabili dello stack impostare `PHPIPAM_BASE_URL` e `PHPIPAM_APP_ID`. Impostare `PHPIPAM_TOKEN` come secret in Dockhand, senza inserirlo nel repository. La configurazione usa l'autenticazione originale via header `token`.
3. Impostare `DOCKER_NETWORK` sul nome della rete Docker esterna esistente (default `proxy_net`). Verificare la rete con `docker network inspect proxy_net`. Collegare il reverse proxy alla stessa rete.
4. Per consentire l'accesso dalla rete Docker usare le variabili qui sotto. Abilitare **Build images on deploy** e mantenere `compose.ports.yml` accanto a `docker-compose.yml` nel checkout Git.

### Accesso dalla rete Docker

```dotenv
DOCKER_NETWORK=proxy_net
MCP_HOST=0.0.0.0
MCP_PORT=8000
MCP_PATH=/mcp/
MCP_PUBLISH=false
```

Con questi valori il proxy raggiunge `http://mcp-phpipam:8000/mcp/`. Se si modifica `MCP_PORT` o `MCP_PATH`, aggiornare anche l'indirizzo usato dal proxy. Senza configurazione esplicita il server ascolta su `127.0.0.1:8000` **dentro il container** ed è irraggiungibile dal proxy e tramite le porte Docker pubblicate.

### Pubblicazione opzionale sull'host Docker

Con `MCP_PUBLISH` assente o `false`, Compose non pubblica porte. Per abilitare l'accesso da `http://127.0.0.1:8010/mcp/` sul server Docker, mantenere `MCP_HOST=0.0.0.0` e impostare nello stack Dockhand o nel file locale `.env`

```dotenv
MCP_PUBLISH=true
MCP_BIND_ADDRESS=127.0.0.1
MCP_PUBLIC_PORT=8010
```

Il mapping usa sempre `MCP_PORT` come destinazione. Per pubblicare su un'interfaccia specifica indicarne l'IP in `MCP_BIND_ADDRESS`. Il servizio MCP non autentica i client. Limitare l'accesso alla rete Docker e proteggere eventuali accessi remoti con autenticazione e TLS. La variabile controlla solo la pubblicazione diretta della porta, indipendentemente dalle regole del reverse proxy.

Dopo una modifica alle variabili eseguire un nuovo deploy dello stack. Per disattivare la pubblicazione riportare `MCP_PUBLISH=false` e ripetere il deploy.

Dockhand sostituisce le variabili nel Compose al momento della creazione del container. Il token è accessibile agli amministratori Docker tramite la configurazione del container; proteggere Docker e i backup della configurazione Dockhand. Per ricreare lo stack usare Dockhand, che reinietta il secret.

## Uso locale

Copiare `.env.example` in `.env`, inserire i valori reali localmente e avviare con `docker compose up -d --build` solo su richiesta esplicita. `.env` è ignorato da Git e dal contesto di build Docker. Il file di esempio contiene esclusivamente segnaposto; non inserirvi credenziali reali. Non committare né pubblicare token.

Per i test offline: `python -m unittest test_read_tools`.
