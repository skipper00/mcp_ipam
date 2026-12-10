"""Offline contract tests; no network and no real credentials."""
import asyncio
import importlib.util
import sys
import types
import unittest
from pathlib import Path

registry = {}
class FakeMCP:
    def __init__(self, *args): pass
    def tool(self, name=None):
        def register(fn):
            registry[name or fn.__name__] = fn
            return fn
        return register

sys.modules['fastmcp'] = types.SimpleNamespace(FastMCP=FakeMCP)
class HTTPError(Exception): pass
class StatusError(HTTPError): pass
sys.modules['httpx'] = types.SimpleNamespace(TimeoutException=HTTPError, HTTPStatusError=StatusError, RequestError=HTTPError)
spec = importlib.util.spec_from_file_location('server', Path(__file__).parent / 'app/server.py')
server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)

class ReadTools(unittest.IsolatedAsyncioTestCase):
    async def test_endpoints_and_original_auth(self):
        paths = []
        async def read(path):
            paths.append(path)
            return {'ok': True}
        original = server._read
        server._read = read
        try:
            await server.get_subnet_details('192.0.2.3/24')
            await server.get_vlan_details(7)
            await server.get_location_details(4)
            await server.get_subnet_usage(5)
            await server.get_all_vlans()
            await server.get_all_vlans_by_zone(4)
            await server.get_all_subnets()
            await server.get_subnet_by_vlan(7)
            await server.get_section_details(3)
            self.assertEqual(paths, ['subnets/cidr/192.0.2.0/24/', 'vlan/7/', 'l2domains/4/', 'subnets/5/usage/', 'vlan/', 'l2domains/4/vlans/', 'subnets/all/', 'vlan/7/subnets/', 'sections/3/'])
            server.TOKEN = 'test-only'
            self.assertEqual(server._headers(), {'token': 'test-only'})
        finally:
            server._read = original

    async def test_search_and_composition(self):
        async def read(path):
            if path == 'subnets/cidr/192.0.2.0/24/':
                data = [{'subnet': '192.0.2.0', 'mask': 24, 'vlanId': 7, 'custom_Allocation': 'test'}]
            elif path == 'vlan/7/': data = {'number': 100, 'name': 'example', 'domainId': 4}
            elif path == 'l2domains/4/': data = {'name': 'test-zone'}
            else: return {'ok': False, 'phpipam': {'code': 404}}
            return {'ok': True, 'phpipam': {'data': data}}
        original = server._read
        server._read = read
        try:
            result = await server.ipam_search_ip('192.0.2.8')
            self.assertEqual(result['matched_cidr'], '192.0.2.0/24')
            self.assertEqual(result['facts']['vlan_id'], 100)
            self.assertEqual(result['facts']['location'], 'test-zone')
            self.assertFalse((await server.ipam_search_ip('198.51.100.1'))['ok'])
        finally: server._read = original

    async def test_failure_stops_search(self):
        calls = []
        async def read(path):
            calls.append(path)
            return {'ok': False, 'status_code': 403}
        original = server._read
        server._read = read
        try:
            self.assertFalse((await server.ipam_search_ip('192.0.2.1'))['ok'])
            self.assertEqual(len(calls), 1)
            self.assertNotIn('create_subnet', registry)
        finally: server._read = original

if __name__ == '__main__': unittest.main()
