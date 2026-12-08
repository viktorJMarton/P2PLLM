package org.p2pai.app

// Compile with the actual platform-independent production state source.
fun main() {
    val original = InferenceState(prompt = "Régi kérdés", answer = "Korábbi válasz",
        phase = InferencePhase.COMPLETED)
    check(original.canSubmitPrompt)
    val ascii = original.withPromptEdit("a".repeat(1024))
    check(ascii.canSubmitPrompt && ascii.prompt.length == 1024)
    val asciiRejected = original.withPromptEdit("a".repeat(1025))
    check(asciiRejected.rejectedOversizeEdit && !asciiRejected.canSubmitPrompt)
    check(asciiRejected.prompt == original.prompt && asciiRejected.answer == original.answer)
    val multibyte = original.withPromptEdit("ő".repeat(512))
    check(multibyte.canSubmitPrompt && multibyte.prompt.toByteArray(Charsets.UTF_8).size == 1024)
    val multibyteRejected = original.withPromptEdit("ő".repeat(513))
    check(multibyteRejected.prompt == original.prompt && !multibyteRejected.canSubmitPrompt)
    val astral = multibyteRejected.withPromptEdit("🙂".repeat(256))
    check(astral.canSubmitPrompt && !astral.rejectedOversizeEdit)
    check(astral.withPromptEdit("🙂".repeat(257)).rejectedOversizeEdit)
    val cleared = multibyteRejected.withPromptEdit("")
    check(!cleared.rejectedOversizeEdit && !cleared.canSubmitPrompt)
    check(cleared.withPromptEdit("Új kérdés").canSubmitPrompt)
    for (phase in listOf(InferencePhase.PREPARING, InferencePhase.RUNNING)) {
        val busy = original.copy(phase = phase)
        check(!busy.canSubmitPrompt && busy.withPromptEdit("Ne módosítsd") == busy)
    }
    println("local_inference_prompt_host_check_passed")
}
