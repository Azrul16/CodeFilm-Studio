"""DNS-pinned HTTP transport: rebindings cannot redirect a public request to LAN."""
import ipaddress
import socket
import ssl
import time
import certifi
import httpcore
import httpx

class PublicNetworkBackend:
    def __init__(self):self.delegate=httpcore.SyncBackend()
    def connect_tcp(self,host,port,timeout=None,local_address=None,socket_options=None):
        entries=socket.getaddrinfo(host,port,type=socket.SOCK_STREAM)
        addresses=list(dict.fromkeys(entry[4][0] for entry in entries))
        if not addresses or any(not ipaddress.ip_address(address).is_global for address in addresses):
            raise httpx.ConnectError('Private or rebinding research destination blocked')
        last=None
        for address in addresses:
            try:
                # Pass a numeric address; httpcore retains the original hostname for
                # HTTP Host and TLS SNI/certificate verification.
                return self.delegate.connect_tcp(address,port,timeout,local_address,socket_options)
            except httpcore.ConnectError as exc:last=exc
        raise last or httpx.ConnectError('No public research address available')
    def connect_unix_socket(self,*args,**kwargs):raise httpx.ConnectError('Unix research sockets are not allowed')
    def sleep(self,seconds):time.sleep(seconds)

class ResponseStream(httpx.SyncByteStream):
    def __init__(self,stream):self.stream=stream
    def __iter__(self):
        try:yield from self.stream
        except httpcore.TimeoutException as exc:raise httpx.ReadTimeout(str(exc)) from exc
        except httpcore.NetworkError as exc:raise httpx.ReadError(str(exc)) from exc
    def close(self):self.stream.close()

class PublicTransport(httpx.BaseTransport):
    def __init__(self):
        self.pool=httpcore.ConnectionPool(ssl_context=ssl.create_default_context(cafile=certifi.where()),network_backend=PublicNetworkBackend(),max_connections=2,max_keepalive_connections=1,retries=1)
    def handle_request(self,request:httpx.Request) -> httpx.Response:
        core=httpcore.Request(method=request.method,url=httpcore.URL(scheme=request.url.raw_scheme,host=request.url.raw_host,port=request.url.port,target=request.url.raw_path),headers=request.headers.raw,content=request.stream,extensions=request.extensions)
        try:response=self.pool.handle_request(core)
        except httpcore.TimeoutException as exc:raise httpx.ConnectTimeout(str(exc)) from exc
        except (httpcore.NetworkError,httpcore.ProtocolError) as exc:raise httpx.ConnectError(str(exc)) from exc
        return httpx.Response(response.status,headers=response.headers,stream=ResponseStream(response.stream),extensions=response.extensions)
    def close(self):self.pool.close()
