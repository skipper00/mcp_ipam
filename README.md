# MCP IPAM

Server MCP HTTP in sola lettura per phpIPAM. Espone `Cerca_su_IPAM`, ricerca e dettagli di subnet, VLAN, domini L2 e sezioni, utilizzo subnet, `get_network_facts` e `ipam_search_ip`. Le chiamate usano GET, TLS verificato e timeout di 20 secondi. Nessuna funzione di scrittura IPAM è esposta.

Gli ID VLAN richiesti dai tool sono ID interni phpIPAM; `facts.vlan_id` è invece il numero VLAN. `ipam_search_ip` cerca IPv4 da /32 a /8 per default; non esegue SSH o query RIPE.

## Deploy con Dockhand

1. Aggiungere il repository Git a Dockhand e creare uno stack Git usando il branch desiderato e `docker-compose.yml`. Il server Docker deve raggiungere l'API phpIPAM e il registry dell'immagine base; configurare la CA aziendale nel trust store dell'immagine se necessario.
2. Nelle variabili dello stack impostare `PHPIPAM_BASE_URL` e `PHPIPAM_APP_ID`. Impostare `PHPIPAM_TOKEN` come secret in Dockhand, senza inserirlo nel repository. La configurazione usa l'autenticazione originale via header `token`.
3. Impostare `DOCKER_NETWORK` sul nome della rete Docker esterna esistente (default `proxy_net`). Il reverse proxy deve essere collegato alla stessa rete e può usare `http://mcp-phpipam:8000/mcp/`, adattando il percorso se `MCP_PATH` è diverso. Verificare la rete con `docker network inspect proxy_net` o crearla con `docker network create proxy_net` se necessario.
4. Abilitare **Build images on deploy**: Compose costruisce l'immagine dal Dockerfile del repository. Eseguire il deploy e verificare log e tool MCP.
5. L'endpoint predefinito è `http://127.0.0.1:8010/mcp/` sul server Docker. `MCP_BIND_ADDRESS` e `MCP_PUBLIC_PORT` permettono di modificare il bind; `MCP_PATH` modifica il percorso. Il server MCP non autentica i client: per accesso remoto predisporre controllo accessi e TLS prima di esporlo.

Dockhand sostituisce le variabili nel Compose al momento della creazione del container. Il token è accessibile agli amministratori Docker tramite la configurazione del container; proteggere Docker e i backup della configurazione Dockhand. Per ricreare lo stack usare Dockhand, che reinietta il secret.

## Uso locale

Copiare `.env.example` in `.env`, inserire i valori reali localmente e avviare con `docker compose up -d --build` solo su richiesta esplicita. `.env` è ignorato da Git e dal contesto di build Docker. Il file di esempio contiene esclusivamente segnaposto; non inserirvi credenziali reali. Non committare né pubblicare token.

Per i test offline: `python -m unittest test_read_tools`.
