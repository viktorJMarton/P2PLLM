package org.p2pai.app

internal const val LOCAL_PROMPT_MAX_UTF8_BYTES = 1024

internal enum class InferencePhase { IDLE, PREPARING, RUNNING, COMPLETED, CANCELLED, ERROR }

internal data class InferenceState(
    val prompt: String = "",
    val answer: String = "",
    val phase: InferencePhase = InferencePhase.IDLE,
    val progress: Int = 0,
    val error: String? = null,
    val stopping: Boolean = false,
    val rejectedOversizeEdit: Boolean = false,
) {
    val busy: Boolean get() = phase == InferencePhase.PREPARING || phase == InferencePhase.RUNNING
    val canSubmitPrompt: Boolean get() = !busy && !rejectedOversizeEdit && prompt.isNotBlank()

    fun withPromptEdit(value: String): InferenceState {
        if (busy) return this
        // Avoid encoding arbitrarily large paste buffers. A rejected edit
        // must never silently turn another press into a request for old text.
        if (value.length > LOCAL_PROMPT_MAX_UTF8_BYTES ||
            value.toByteArray(Charsets.UTF_8).size > LOCAL_PROMPT_MAX_UTF8_BYTES
        ) {
            return copy(error = null, rejectedOversizeEdit = true)
        }
        return copy(prompt = value, error = null, rejectedOversizeEdit = false)
    }
}
