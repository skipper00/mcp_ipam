# MCP IPAM

Trasporto HTTP configurato dalle variabili MCP_HOST, MCP_PORT e MCP_PATH. Autenticazione originale mantenuta: PHPIPAM_BASE_URL, PHPIPAM_APP_ID e PHPIPAM_TOKEN; il token viene inviato nell'header `token`.

Oltre a `Cerca_su_IPAM`, il server espone esclusivamente letture: get_subnet_details, get_vlan_details, get_location_details, get_subnet_usage, get_all_vlans, get_all_vlans_by_zone, get_all_subnets, get_subnet_by_vlan, get_section_details, get_network_facts e ipam_search_ip.

Gli ID VLAN sono ID interni phpIPAM; il campo `facts.vlan_id` del riepilogo è invece il numero VLAN, come nello script originale. Location indica il dominio L2. I risultati contengono `ok` e `phpipam` oppure `facts`; gli errori espongono `ok: false`. Le richieste usano solo GET con TLS verificato e timeout 20 secondi.

`ipam_search_ip` cerca reti IPv4 da /32 a /8 per default, interrompendosi sugli errori diversi da 404. Non esegue comandi SSH o query RIPE. Non sono incluse create_subnet, link_subnet o create_vlan.

Conservare i segreti solo nel .env locale escluso da Git. La build usa il Dockerfile esistente; compose fa riferimento all'immagine mcp-phpipam:dev. Non avviare o riavviare container senza richiesta esplicita di Luca.
