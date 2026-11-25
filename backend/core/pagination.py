from rest_framework.pagination import LimitOffsetPagination
from rest_framework.response import Response


class ApiPagination(LimitOffsetPagination):
    """
    ?limit=50&offset=0   (default 50, at most 100)
    Answers { "data": [...], "meta": { "total": 10, "limit": 50, "offset": 0, ...extra } }
    """
    default_limit = 50
    max_limit = 100

    def get_paginated_response(self, data, extra=None):
        meta = {"total": self.count, "limit": self.limit, "offset": self.offset}
        meta.update(extra or {})
        return Response({"data": data, "meta": meta})
