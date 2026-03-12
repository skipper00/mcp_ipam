import os
from urllib.parse import quote
import httpx
from fastmcp import FastMCP

mcp = FastMCP("aruba-phpipam")

BASE_URL = os.getenv("PHPIPAM_BASE_URL", "https://ipam.ad.aruba.it").rstrip("/")
APP_ID = os.getenv("PHPIPAM_APP_ID", "lrapi")
TOKEN = os.getenv("PHPIPAM_TOKEN", "")

MCP_HOST = os.getenv("MCP_HOST", "0.0.0.0")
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

if __name__ == "__main__":
    mcp.run(transport="http", host=MCP_HOST, port=MCP_PORT, path=MCP_PATH)