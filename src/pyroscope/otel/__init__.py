import typing

from opentelemetry.sdk.trace import (
    Span,
    ReadableSpan,
    SpanProcessor,
)
from opentelemetry.context import Context

import pyroscope

PROFILE_ID_SPAN_ATTRIBUTE_KEY = 'pyroscope.profile.id'


def _is_root_span(span: ReadableSpan) -> bool:
    return span.parent is None or span.parent.is_remote


# A span processor that sets a common identifier in spans and profiling samples, so that they can be linked together.
# For the lifetime of each root span it sets the tracing context of the calling thread, which the Signal CPU profiler
# keeps in pthread specifics and records with every sample of the thread.
class PyroscopeSpanProcessor(SpanProcessor):

    def on_start(
        self, span: Span, parent_context: typing.Optional[Context] = None
    ) -> None:
        if not _is_root_span(span):
            return
        context = span.get_span_context()
        span.set_attribute(PROFILE_ID_SPAN_ATTRIBUTE_KEY, format(context.span_id, "016x"))
        pyroscope.set_tracing_context(
            context.span_id,
            pyroscope.register_span_name(span.name),
            context.trace_id,
        )

    def on_end(self, span: ReadableSpan) -> None:
        if _is_root_span(span):
            pyroscope.clear_tracing_context()

    def shutdown(self) -> None:
        pass

    def force_flush(self, timeout_millis: int = 30000) -> bool:
        return True
