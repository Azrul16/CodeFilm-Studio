import socket
import pytest
import httpx
from backend.public_transport import PublicNetworkBackend

def entry(address):return (socket.AF_INET,socket.SOCK_STREAM,6,'',(address,443))

def test_rebinding_private_address_never_connected(monkeypatch):
    backend=PublicNetworkBackend();calls=[]
    monkeypatch.setattr('socket.getaddrinfo',lambda *a,**kw:[entry('127.0.0.1')])
    monkeypatch.setattr(backend.delegate,'connect_tcp',lambda *args:calls.append(args))
    with pytest.raises(httpx.ConnectError):backend.connect_tcp('rebound.example',443)
    assert not calls

def test_numeric_public_destination_pinned(monkeypatch):
    backend=PublicNetworkBackend();calls=[]
    monkeypatch.setattr('socket.getaddrinfo',lambda *a,**kw:[entry('1.1.1.1')])
    monkeypatch.setattr(backend.delegate,'connect_tcp',lambda *args:calls.append(args) or 'stream')
    assert backend.connect_tcp('public.example',443)=='stream'
    assert calls[0][0]=='1.1.1.1'
