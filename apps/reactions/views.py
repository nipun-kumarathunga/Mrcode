"""REST API views for Fire reactions on TechnologyUpdates."""

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsVerifiedUser

from .services import add_fire_reaction, remove_fire_reaction


class FireReactionView(APIView):
    """Add or remove the authenticated verified user's Fire reaction on an update."""

    permission_classes = [IsVerifiedUser]

    def post(self, request, pk: int):
        created, fire_count = add_fire_reaction(user=request.user, update_id=pk)
        http_status = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response(
            {
                "update_id": pk,
                "reaction_type": "fire",
                "user_has_reacted": True,
                "created": created,
                "fire_count": fire_count,
            },
            status=http_status,
        )

    def delete(self, request, pk: int):
        removed, fire_count = remove_fire_reaction(user=request.user, update_id=pk)
        return Response(
            {
                "update_id": pk,
                "reaction_type": "fire",
                "user_has_reacted": False,
                "removed": removed,
                "fire_count": fire_count,
            },
            status=status.HTTP_200_OK,
        )
