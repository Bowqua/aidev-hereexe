class AuthenticationRequired(Exception):
    pass


def require_actor(request):
    raise NotImplementedError("Actor lookup")


def owned_trip_queryset(queryset, actor_id, trip_id):
    raise NotImplementedError("Owner-scoped lookup")
