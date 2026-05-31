"""Chat SSE streaming endpoint."""

from __future__ import annotations
import json
import asyncio
from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from app.storage.models import ChatRequest
from app.orchestrator.agent import handle_chat_message

router = APIRouter()


@router.post("/api/chat")
async def chat_stream(request: Request, body: ChatRequest):
    """
    Stream a chat response using Server-Sent Events.
    
    Event types:
    - activity: Live status updates
    - tool_call: Tool invocation notification
    - tool_result: Tool execution result
    - latent_progress: Latent discovery progress update
    - latent_artifact: Full latent reasoning artifact
    - reasoning: Structured rationale summary
    - sources: List of sources used
    - token: Streamed response token
    - confidence: Confidence score
    - chat_title: Auto-generated chat title (for new chats)
    - done: Stream complete
    - error: Error message
    """
    cancel_event = asyncio.Event()

    async def event_generator():
        try:
            async for event in handle_chat_message(
                chat_id=body.chat_id,
                user_message=body.message,
                cancel_event=cancel_event,
                max_latent_variables=body.max_latent_variables,
            ):
                if await request.is_disconnected():
                    cancel_event.set()
                    break

                event_type = event.get("type", "unknown")
                data = json.dumps(event)
                yield f"event: {event_type}\ndata: {data}\n\n"

                # Small yield for responsiveness
                await asyncio.sleep(0)

        except asyncio.CancelledError:
            cancel_event.set()
            yield f"event: error\ndata: {json.dumps({'type': 'error', 'message': 'Request cancelled'})}\n\n"
        except Exception as e:
            yield f"event: error\ndata: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
