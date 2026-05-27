from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from typing import Callable

from langgraph.graph import END, START, StateGraph

from app.agents import builder, critic, judge, retriever, router, web_agent
from app.agents.state import CareerRAGState
from app.config import settings


def _route_after_retriever(state: CareerRAGState) -> str:
    return "web" if state.get("need_web") else "build"


def build_graph():
    graph = StateGraph(CareerRAGState)
    graph.add_node("retriever", retriever.run)
    graph.add_node("web_agent", web_agent.run)
    graph.add_node("builder", builder.run)
    graph.add_node("critic", critic.run)
    graph.add_node("judge", judge.run)

    graph.add_edge(START, "retriever")
    graph.add_conditional_edges("retriever", _route_after_retriever, {"web": "web_agent", "build": "builder"})
    graph.add_edge("web_agent", "builder")
    graph.add_edge("builder", "critic")
    graph.add_edge("critic", "judge")
    graph.add_edge("judge", END)
    return graph.compile()


compiled_graph = build_graph()


def run_graph(query: str, mode: str = "general", use_web: bool = True, llm_provider: str | None = None) -> CareerRAGState:
    inferred_mode = router.infer_mode(query, mode)
    initial: CareerRAGState = {
        "query": query,
        "mode": inferred_mode,
        "use_web": use_web,
        "llm_provider": settings.effective_provider(llm_provider),
        "messages": [],
        "retrieved_context": [],
        "web_context": [],
    }
    return compiled_graph.invoke(initial)


async def _call_node(fn: Callable[[dict], dict], state: dict) -> dict:
    return await asyncio.to_thread(fn, state)


async def run_debate_stream(
    query: str,
    mode: str = "general",
    use_web: bool = True,
    llm_provider: str | None = None,
) -> AsyncIterator[dict]:
    state: dict = {
        "query": query,
        "mode": router.infer_mode(query, mode),
        "use_web": use_web,
        "llm_provider": settings.effective_provider(llm_provider),
        "messages": [],
        "retrieved_context": [],
        "web_context": [],
    }

    update = await _call_node(retriever.run, state)
    state.update(update)
    yield {"type": "agent_message", "node": "retriever", "message": state["messages"][-1]}
    await asyncio.sleep(0.12)

    if state.get("need_web"):
        update = await _call_node(web_agent.run, state)
        state.update(update)
        yield {"type": "agent_message", "node": "web_agent", "message": state["messages"][-1]}
        await asyncio.sleep(0.12)

    for node_name, node_fn in [("builder", builder.run), ("critic", critic.run), ("judge", judge.run)]:
        update = await _call_node(node_fn, state)
        state.update(update)
        yield {"type": "agent_message", "node": node_name, "message": state["messages"][-1]}
        await asyncio.sleep(0.12)

    yield {"type": "final", "state": state}
