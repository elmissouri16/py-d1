from __future__ import annotations

from ..transport import Transport


class EndpointsBase:
    """Base class for endpoint groups, providing access to the transport."""

    _transport: Transport

    def __init__(self, transport: Transport) -> None:
        self._transport = transport
