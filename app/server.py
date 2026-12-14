import os
import ipaddress
from urllib.parse import quote
import httpx
from fastmcp import FastMCP

mcp = FastMCP("aruba-phpipam")

BASE_URL = os.getenv("PHPIPAM_BASE_URL", "https://ipam.ad.aruba.it").rstrip("/")
APP_ID = os.getenv("PHPIPAM_APP_ID", "lrapi")
TOKEN = os.getenv("PHPIPAM_TOKEN", "")

MCP_HOST = os.getenv("MCP_HOST", "127.0.0.1")
MCP_PORT = int(os.getenv("MCP_PORT", "8000"))
MCP_PATH = os.getenv("MCP_PATH", "/mcp/")

def _api(path: str) -> str:
    return f"{BASE_URL}/api/{APP_ID}/{path.lstrip('/')}"

def _headers() -> dict:
    if not TOKEN:
        raise RuntimeError("Missing PHPIPAM_TOKEN env var")
    return {"token": TOKEN}

def _summarize_phpipam(resp: dict) -> dict:
    """
    Crea un sommario leggero senza alterare il payload.
    Conta elementi per ogni risorsa e riporta i code.
    """
    out = {
        "top_code": resp.get("code"),
        "success": resp.get("success"),
        "time": resp.get("time"),
        "resources": {}
    }

    data = resp.get("data") or {}
    for k, v in data.items():
        if k == "search_filter":
            continue
        if isinstance(v, dict):
            code = v.get("code")
            dv = v.get("data")
            count = len(dv) if isinstance(dv, list) else (0 if code == 404 else None)
            out["resources"][k] = {
                "code": code,
                "count": count,
                "message": dv if isinstance(dv, str) else None
            }
    out["search_filter"] = data.get("search_filter")
    return out

@mcp.tool(name="Cerca_su_IPAM")
async def cerca_su_ipam(query: str) -> dict:
    """
    Search globale su phpIPAM (custom Aruba):
    GET /api/lrapi/search/<query>/

    Restituisce:
    - summary: conteggi/codici per risorsa
    - phpipam: risposta completa strutturata
    """
    q = (query or "").strip()
    if not q:
        return {"ok": False, "error": "query vuota"}

    q_enc = quote(q, safe="")
    url = _api(f"search/{q_enc}/")

    try:
        async with httpx.AsyncClient(timeout=20.0, verify=True) as client:
            r = await client.get(url, headers=_headers())
            r.raise_for_status()

            resp = r.json()
            return {
                "ok": True,
                "summary": _summarize_phpipam(resp),
                "phpipam": resp
            }

    except httpx.TimeoutException:
        return {"ok": False, "error": "Timeout verso phpIPAM"}
    except httpx.HTTPStatusError as e:
        return {
            "ok": False,
            "error": f"Errore HTTP da phpIPAM: {e.response.status_code}",
            "body": e.response.text[:1500],
        }
    except Exception as e:
        return {"ok": False, "error": f"Errore interno MCP: {str(e)}"}

async def _read(path: str) -> dict:
    """Execute a GET using the project's original authentication."""
    try:
        async with httpx.AsyncClient(timeout=20.0, verify=True) as client:
            response = await client.get(_api(path), headers=_headers())
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict):
                return {"ok": False, "error": "Risposta phpIPAM non valida"}
            code = payload.get("code")
            ok = payload.get("success") is not False and (code is None or str(code).startswith("2"))
            return {"ok": ok, "phpipam": payload}
    except httpx.TimeoutException:
        return {"ok": False, "error": "Timeout verso phpIPAM"}
    except httpx.HTTPStatusError as exc:
        return {"ok": False, "error": f"Errore HTTP da phpIPAM: {exc.response.status_code}", "status_code": exc.response.status_code}
    except (httpx.RequestError, ValueError, RuntimeError):
        return {"ok": False, "error": "Impossibile leggere i dati phpIPAM"}

def _id(value: int) -> int:
    if isinstance(value, bool) or value <= 0:
        raise ValueError("L'ID interno phpIPAM deve essere positivo")
    return value

def _record(result: dict) -> dict:
    if not result.get("ok"):
        raise ValueError("Risorsa phpIPAM non disponibile")
    data = result["phpipam"].get("data")
    if isinstance(data, list):
        data = data[0] if data else None
    if not isinstance(data, dict):
        raise ValueError("Risorsa phpIPAM vuota o non valida")
    return data

@mcp.tool()
async def get_subnet_details(cidr: str) -> dict:
    """Legge una subnet per CIDR IPv4 o IPv6; normalizza eventuali host bit."""
    network = ipaddress.ip_network(cidr, strict=False)
    return await _read(f"subnets/cidr/{network}/")

@mcp.tool()
async def get_vlan_details(vlan_id: int) -> dict:
    """Dettagli VLAN per ID interno phpIPAM, non per numero VLAN 802.1Q."""
    return await _read(f"vlan/{_id(vlan_id)}/")

@mcp.tool()
async def get_location_details(domain_id: int) -> dict:
    """Legge il dominio L2; negli script originali rappresenta zona/location."""
    return await _read(f"l2domains/{_id(domain_id)}/")

@mcp.tool()
async def get_subnet_usage(subnet_id: int) -> dict:
    """Legge le statistiche di utilizzo della subnet per ID interno."""
    return await _read(f"subnets/{_id(subnet_id)}/usage/")

@mcp.tool()
async def get_all_vlans() -> dict:
    """Elenca tutte le VLAN visibili al token del progetto."""
    return await _read("vlan/")

@mcp.tool()
async def get_all_vlans_by_zone(zone_id: int) -> dict:
    """Elenca le VLAN del dominio L2 indicato dall'ID interno."""
    return await _read(f"l2domains/{_id(zone_id)}/vlans/")

@mcp.tool()
async def get_all_subnets() -> dict:
    """Elenca tutte le subnet visibili al token; la risposta può essere ampia."""
    return await _read("subnets/all/")

@mcp.tool()
async def get_subnet_by_vlan(vlan_id: int) -> dict:
    """Legge le subnet associate all'ID interno di una VLAN."""
    return await _read(f"vlan/{_id(vlan_id)}/subnets/")

@mcp.tool()
async def get_section_details(section_id: int) -> dict:
    """Legge una sezione phpIPAM per ID interno."""
    return await _read(f"sections/{_id(section_id)}/")

async def _network_facts(cidr: str) -> dict:
    network = ipaddress.ip_network(cidr, strict=False)
    subnet_result = await _read(f"subnets/cidr/{network}/")
    if not subnet_result.get("ok"):
        return subnet_result
    try:
        subnet = _record(subnet_result)
        facts = {"network": subnet.get("subnet"), "mask": subnet.get("mask"),
                 "sectionId": subnet.get("sectionId"), "network_description": subnet.get("description"),
                 "allocation": subnet.get("custom_Allocation"), "vlan_id": None,
                 "vlan_name": None, "location": None}
        warnings = []
        vlan_id = subnet.get("vlanId")
        if vlan_id and str(vlan_id) != "0":
            vlan = _record(await _read(f"vlan/{_id(int(vlan_id))}/"))
            facts.update(vlan_id=vlan.get("number"), vlan_name=vlan.get("name"))
            domain_id = vlan.get("domainId")
            if domain_id and str(domain_id) != "0":
                domain = _record(await _read(f"l2domains/{_id(int(domain_id))}/"))
                facts["location"] = domain.get("name")
        else:
            warnings.append("Subnet senza VLAN associata")
        return {"ok": True, "facts": facts, "warnings": warnings}
    except (ValueError, TypeError, KeyError):
        return {"ok": False, "error": "Dati subnet/VLAN/dominio incompleti o non disponibili"}

@mcp.tool()
async def get_network_facts(cidr: str) -> dict:
    """Riepilogo CIDR: subnet, allocation, sezione, numero/nome VLAN e dominio L2."""
    return await _network_facts(cidr)

@mcp.tool()
async def ipam_search_ip(ip: str, min_prefix: int = 8) -> dict:
    """Cerca il CIDR registrato più specifico contenente un IPv4, da /32 a min_prefix.

    Default /8 come nello script originale. Usa solo phpIPAM, senza RIPE o SSH.
    """
    address = ipaddress.IPv4Address(ip)
    if not 0 <= min_prefix <= 32:
        raise ValueError("min_prefix deve essere tra 0 e 32")
    for prefix in range(32, min_prefix - 1, -1):
        cidr = str(ipaddress.ip_network(f"{address}/{prefix}", strict=False))
        result = await _network_facts(cidr)
        if result.get("ok"):
            return {**result, "ip": str(address), "matched_cidr": cidr}
        code = result.get("status_code", result.get("phpipam", {}).get("code"))
        if str(code) != "404":
            return result
    return {"ok": False, "error": "Nessuna subnet trovata nell'intervallo richiesto"}

if __name__ == "__main__":
    mcp.run(transport="http", host=MCP_HOST, port=MCP_PORT, path=MCP_PATH)
