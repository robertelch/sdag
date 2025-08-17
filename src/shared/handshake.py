from dataclasses import dataclass

@dataclass
class Handshake:
    supported_sites: list[str]