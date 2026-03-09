import logging

from fastapi import APIRouter, HTTPException, Query, status

from api_service.models import ActivityEvent
from api_service.services.activity_service import ActivityService
from api_service.services.event_publisher import EventPublisher

router = APIRouter()
publisher = EventPublisher()
activity_service = ActivityService()
logger = logging.getLogger("api_service.routes")


@router.post("/activities", status_code=status.HTTP_202_ACCEPTED)
def publish_activity(event: ActivityEvent):
    try:
        logger.info('event_publish_requested event_id=%s user_id=%s', event.event_id, event.user_id)
        publisher.publish_event(event.model_dump(mode="json"))
        logger.info('event_publish_accepted event_id=%s', event.event_id)
        return {
            "status": "accepted",
            "message": "Activity accepted for asynchronous processing",
            "event_id": event.event_id,
        }
    except Exception as exc:
        logger.exception("event_publish_failed")
        raise HTTPException(status_code=500, detail=f"Failed to queue event: {exc}") from exc


@router.get("/users/{user_id}/activities")
def get_user_activities(user_id: str, limit: int = Query(default=10, ge=1, le=100)):
    try:
        result = activity_service.get_user_activities(user_id=user_id, limit=limit)
        logger.info('user_activities_fetched user_id=%s source=%s count=%s', user_id, result["source"], len(result["activities"]))
        return {
            "status": "success",
            "source": result["source"],
            "count": len(result["activities"]),
            "activities": result["activities"],
        }
    except Exception as exc:
        logger.exception("user_activities_fetch_failed")
        raise HTTPException(status_code=500, detail=f"Failed to fetch user activities: {exc}") from exc


@router.get("/activities/recent")
def get_recent_activities(limit: int = Query(default=10, ge=1, le=100)):
    try:
        result = activity_service.get_recent_activities(limit=limit)
        logger.info('recent_activities_fetched source=%s count=%s', result["source"], len(result["activities"]))
        return {
            "status": "success",
            "source": result["source"],
            "count": len(result["activities"]),
            "activities": result["activities"],
        }
    except Exception as exc:
        logger.exception("recent_activities_fetch_failed")
        raise HTTPException(status_code=500, detail=f"Failed to fetch recent activities: {exc}") from exc
