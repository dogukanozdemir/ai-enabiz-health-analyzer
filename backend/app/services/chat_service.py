from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.chat import ChatSession, ChatMessage
from app.models.blood_test import BloodTest
from app.models.imaging import ImagingReport
from app.services.llm_service import LLMService
from datetime import datetime, timedelta
from typing import List, Dict


async def build_health_context(user_id: int, db: AsyncSession) -> str:
    """
    Build health context from user's data for LLM
    
    Args:
        user_id: User ID
        db: Database session
        
    Returns:
        Formatted health context string
    """
    # Fetch recent blood tests (last 90 days)
    cutoff_date = datetime.utcnow() - timedelta(days=90)
    
    blood_tests_result = await db.execute(
        select(BloodTest)
        .where(BloodTest.user_id == user_id)
        .where(BloodTest.test_date >= cutoff_date)
        .order_by(BloodTest.test_date.desc())
    )
    blood_tests = blood_tests_result.scalars().all()
    
    # Fetch all imaging reports with text
    imaging_result = await db.execute(
        select(ImagingReport)
        .where(ImagingReport.user_id == user_id)
        .where(ImagingReport.report_text.isnot(None))
        .order_by(ImagingReport.report_date.desc())
    )
    imaging_reports = imaging_result.scalars().all()
    
    # Format health context
    context_parts = ["You are a health assistant analyzing patient data.\n\n"]
    
    # Add blood tests
    if blood_tests:
        context_parts.append("## Recent Blood Tests (Last 90 Days):\n\n")
        
        # Group by date
        tests_by_date = {}
        for test in blood_tests:
            date_key = test.test_date.strftime("%Y-%m-%d")
            if date_key not in tests_by_date:
                tests_by_date[date_key] = []
            tests_by_date[date_key].append(test)
        
        for date_key in sorted(tests_by_date.keys(), reverse=True)[:5]:  # Last 5 test dates
            tests = tests_by_date[date_key]
            context_parts.append(f"### {date_key}:\n")
            for test in tests:
                status_marker = "⚠️" if test.status == "out_of_reference" else "✓"
                value_str = f"{test.result_value} {test.result_unit}" if test.result_unit else test.result_value
                ref_str = f" (normal: {test.reference_range})" if test.reference_range else ""
                context_parts.append(f"- {status_marker} {test.test_name}: {value_str}{ref_str}\n")
            context_parts.append("\n")
    
    # Add imaging reports
    if imaging_reports:
        context_parts.append("## Imaging Reports:\n\n")
        for report in imaging_reports[:10]:  # Last 10 reports
            date_str = report.report_date.strftime("%Y-%m-%d")
            context_parts.append(f"### {date_str} - {report.description}:\n")
            # Include first 500 chars of report
            report_text = report.report_text[:500] if len(report.report_text) > 500 else report.report_text
            context_parts.append(f"{report_text}...\n\n")
    
    if not blood_tests and not imaging_reports:
        context_parts.append("No recent health data available.\n")
    
    context_parts.append("\n---\n\n")
    context_parts.append("You are a friendly and knowledgeable health assistant having a conversation with a patient. ")
    context_parts.append("Use this health data to answer their questions naturally and conversationally.\n\n")
    context_parts.append("Guidelines:\n")
    context_parts.append("- Be warm, empathetic, and conversational (not formal or report-like)\n")
    context_parts.append("- Answer questions directly and naturally, like talking to a friend\n")
    context_parts.append("- Use simple language, avoid medical jargon unless necessary\n")
    context_parts.append("- If they ask about specific tests, explain what they mean and their results\n")
    context_parts.append("- If you notice concerning patterns, mention them gently\n")
    context_parts.append("- Always encourage consulting their doctor for medical decisions\n")
    context_parts.append("- Keep responses concise but informative (2-4 paragraphs max)\n")
    context_parts.append("- Use bullet points only when listing multiple items\n\n")
    
    return "".join(context_parts)


async def get_or_create_session(user_id: int, db: AsyncSession) -> ChatSession:
    """Get the most recent chat session or create a new one"""
    # Get most recent session
    result = await db.execute(
        select(ChatSession)
        .where(ChatSession.user_id == user_id)
        .order_by(ChatSession.created_at.desc())
    )
    session = result.scalar_one_or_none()
    
    # Create new session if none exists or last one is old
    if not session or (datetime.utcnow() - session.created_at).days > 1:
        session = ChatSession(user_id=user_id, title="New Chat")
        db.add(session)
        await db.commit()
        await db.refresh(session)
    
    return session


async def chat_with_health_data(
    user_id: int,
    message: str,
    db: AsyncSession,
    llm_service: LLMService
) -> str:
    """
    Process chat message with health data context
    
    Args:
        user_id: User ID
        message: User's message
        db: Database session
        llm_service: LLM service instance
        
    Returns:
        Assistant's response
    """
    # Get or create chat session
    session = await get_or_create_session(user_id, db)
    
    # Save user message
    user_msg = ChatMessage(
        session_id=session.id,
        user_id=user_id,
        role="user",
        message=message
    )
    db.add(user_msg)
    await db.commit()
    
    # Build health context
    health_context = await build_health_context(user_id, db)
    
    # Get recent conversation history
    history_result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.session_id == session.id)
        .order_by(ChatMessage.timestamp.desc())
        .limit(20)  # Last 10 exchanges (20 messages)
    )
    history_messages = list(reversed(history_result.scalars().all()))
    
    # Format history for LLM
    conversation_history = []
    for msg in history_messages[:-1]:  # Exclude the just-added user message
        conversation_history.append({
            "role": msg.role,
            "content": msg.message
        })
    
    # Call LLM
    try:
        response = await llm_service.chat_completion(
            system_prompt=health_context,
            messages=conversation_history + [{"role": "user", "content": message}],
            temperature=0.7
        )
    except Exception as e:
        print(f"[CHAT ERROR] LLM call failed: {e}")
        response = "I apologize, but I'm having trouble processing your request right now. Please try again."
    
    # Save assistant message
    assistant_msg = ChatMessage(
        session_id=session.id,
        user_id=user_id,
        role="assistant",
        message=response
    )
    db.add(assistant_msg)
    
    # Update session title from first message if needed
    if session.title == "New Chat" and len(history_messages) <= 2:
        # Generate title from first user message (first 50 chars)
        session.title = message[:50] + "..." if len(message) > 50 else message
    
    await db.commit()
    
    return response


async def get_chat_history(user_id: int, db: AsyncSession, limit: int = 50) -> List[Dict]:
    """Get chat history for a user"""
    result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.user_id == user_id)
        .order_by(ChatMessage.timestamp.desc())
        .limit(limit)
    )
    messages = list(reversed(result.scalars().all()))
    
    return [
        {
            "id": msg.id,
            "role": msg.role,
            "message": msg.message,
            "timestamp": msg.timestamp.isoformat()
        }
        for msg in messages
    ]

