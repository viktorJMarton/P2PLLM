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
    checkLocalModelPreparation()
    println("local_inference_prompt_host_check_passed")
}

private fun checkLocalModelPreparation() {
    val directory = java.nio.file.Files.createTempDirectory("p2p-preparation-test").toFile()
    try {
        val bytes = ByteArray(3 * 1024 * 1024 + 17) { (it % 251).toByte() }
        val digest = java.security.MessageDigest.getInstance("SHA-256").digest(bytes)
            .joinToString("") { "%02x".format(it) }
        val points = mutableListOf<Int>()
        var opens = 0
        fun prepare(
            progress: LocalModelPreparationProgress,
            name: String = "probe",
            base: Int = 0,
            weight: Int = 96,
            blob: ByteArray = bytes,
            cancelAfter: Int? = null,
        ) = prepareLocalModelAsset(directory, name, bytes.size.toLong(), digest, base, weight, progress, {
            if (cancelAfter != null && (points.lastOrNull() ?: 0) >= cancelAfter) throw InterruptedException()
        }) {
            opens++
            blob.inputStream()
        }
        fun ordered() = check(points.zipWithNext().all { (a, b) -> a < b } && points.all { it in 1..99 })
        fun newProgress() = LocalModelPreparationProgress { points.add(it) }

        val cold = newProgress()
        val path = prepare(cold)
        check(opens == 1 && path.readBytes().contentEquals(bytes))
        check(points.first() in 32..63 && points.any { it in 64..95 } && points.last() == 96)
        prepare(cold, "tokenizer", 96, 3)
        check(points.last() == 99 && opens == 2)
        ordered()

        points.clear()
        prepare(newProgress())
        check(opens == 2 && points.first() in 1..32 && points.last() == 96)
        ordered()

        points.clear()
        path.writeBytes(ByteArray(bytes.size))
        prepare(newProgress())
        check(opens == 3 && path.readBytes().contentEquals(bytes))
        check(points.first() in 1..32 && points.any { it in 33..63 } && points.last() == 96)
        ordered()

        for (invalid in listOf(bytes.copyOf(bytes.size - 1), bytes.copyOf(bytes.size + 1), ByteArray(bytes.size))) {
            points.clear()
            check(path.delete())
            check(runCatching { prepare(newProgress(), blob = invalid) }.exceptionOrNull() is java.io.IOException)
            check(!path.exists() && !directory.resolve("probe.partial").exists() && points.none { it >= 96 })
            ordered()
            prepare(newProgress())
        }

        for (threshold in listOf(35, 65)) {
            points.clear()
            if (path.exists()) check(path.delete())
            check(runCatching { prepare(newProgress(), cancelAfter = threshold) }.exceptionOrNull() is InterruptedException)
            check(!path.exists() && !directory.resolve("probe.partial").exists() && points.none { it >= 96 })
            ordered()
        }

        points.clear()
        val badTokenizer = newProgress()
        prepare(badTokenizer)
        val invalidTokenizer = runCatching {
            prepare(badTokenizer, "bad-tokenizer", 96, 3, blob = ByteArray(bytes.size))
        }.exceptionOrNull()
        check(invalidTokenizer is java.io.IOException && points.last() == 98)
        check(!directory.resolve("bad-tokenizer").exists() && !directory.resolve("bad-tokenizer.partial").exists())
        ordered()

        points.clear()
        val pins = newProgress()
        for ((size, base, weight) in listOf(Triple(468633472L, 0, 96), Triple(11422654L, 96, 3))) {
            for (pass in AssetReadPass.entries) {
                var done = 0L
                while (done < size) {
                    done = minOf(done + 1024 * 1024, size)
                    pins.onBytes(base, weight, pass, done, size)
                }
            }
            check(points.last() < base + weight)
            pins.assetReady(base, weight)
        }
        ordered()
        check(points.last() == 99 && points.size <= 99)
        println("local_model_preparation_host_check_passed")
    } finally {
        directory.deleteRecursively()
    }
}
