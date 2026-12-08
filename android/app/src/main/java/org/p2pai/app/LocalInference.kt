package org.p2pai.app

import android.content.Context
import android.os.Handler
import android.os.Looper
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import java.io.File
import java.io.IOException
import java.util.concurrent.Executors
import java.util.concurrent.atomic.AtomicBoolean

internal object LocalInferenceNative {
    init { System.loadLibrary("p2p_inference") }
    external fun generate(modelPath: String, tokenizerPath: String, prompt: String, requestId: Long): String
    external fun cancel(requestId: Long)
}

// Process ownership prevents Activity recreation from opening or recovering live work.
// State contains chat only in memory; no SavedStateHandle, file or diagnostic logging.
internal object LocalInferenceController {
    private val worker = Executors.newSingleThreadExecutor()
    private val cancellationWorker = Executors.newSingleThreadExecutor()
    private val main = Handler(Looper.getMainLooper())
    private val cancelled = AtomicBoolean(false)
    @Volatile private var active = false
    private var requestId = 0L
    var state by mutableStateOf(InferenceState())
        private set

    fun editPrompt(value: String) {
        if (!active) state = state.withPromptEdit(value)
    }

    fun generate(context: Context) {
        if (active || !state.canSubmitPrompt) return
        val prompt = state.prompt
        if (prompt.isBlank() || prompt.indexOf('\u0000') >= 0 || prompt.contains("<|") ||
            prompt.contains("|>") || prompt.contains("<think>") || prompt.contains("</think>") ||
            prompt.toByteArray(Charsets.UTF_8).size > LOCAL_PROMPT_MAX_UTF8_BYTES
        ) {
            state = state.copy(phase = InferencePhase.ERROR,
                error = "Adj meg legfeljebb 1024 UTF-8 bájtnyi kérdést, vezérlőjelölők nélkül.")
            return
        }
        active = true
        requestId += 1
        val generationId = requestId
        cancelled.set(false)
        state = state.copy(answer = "", phase = InferencePhase.PREPARING, progress = 0,
            error = null, stopping = false)
        val app = context.applicationContext
        worker.execute {
            var result: String? = null
            var error: String? = null
            try {
                val directory = File(app.noBackupFilesDir, "local-inference")
                if (!directory.isDirectory && !directory.mkdirs()) throw IOException()
                val progress = LocalModelPreparationProgress { percent ->
                    publish { if (cancelled.get()) it else it.copy(progress = percent) }
                }
                val model = prepareLocalModelAsset(directory, "model.pte", BuildConfig.LOCAL_MODEL_BYTES,
                    BuildConfig.LOCAL_MODEL_SHA256, 0, 96, progress, ::checkCancelled) {
                    app.assets.open("local-model/model.pte")
                }
                val tokenizer = prepareLocalModelAsset(directory, "tokenizer.json", BuildConfig.LOCAL_TOKENIZER_BYTES,
                    BuildConfig.LOCAL_TOKENIZER_SHA256, 96, 3, progress, ::checkCancelled) {
                    app.assets.open("local-model/tokenizer.json")
                }
                checkCancelled()
                publish { it.copy(phase = InferencePhase.RUNNING, progress = 100) }
                checkCancelled()
                result = LocalInferenceNative.generate(model.absolutePath, tokenizer.absolutePath, prompt, generationId)
                if (result.toByteArray(Charsets.UTF_8).size > 16384 || result.isBlank()) {
                    result = null
                    error = "A helyi modell nem adott megjeleníthető választ. Próbáld újra."
                }
            } catch (_: InterruptedException) {
                cancelled.set(true)
            } catch (_: LinkageError) {
                error = "A helyi AI ezen a készüléken nem tölthető be."
            } catch (_: Exception) {
                // Native exception details may carry implementation data. Never render or log them.
                error = "A helyi AI indítása vagy futtatása nem sikerült. Próbáld újra."
            } finally {
                val answer = result.orEmpty()
                val failure = error
                // Drain cancellation before allowing another call: a late cancel must never
                // cancel the next request. This worker remains the sole generation owner.
                cancellationWorker.execute {
                    main.post {
                        active = false
                        state = state.copy(
                            phase = when {
                                cancelled.get() -> InferencePhase.CANCELLED
                                failure != null -> InferencePhase.ERROR
                                else -> InferencePhase.COMPLETED
                            },
                            answer = if (cancelled.get()) "" else answer,
                            error = if (cancelled.get()) null else failure,
                            stopping = false,
                        )
                    }
                }
            }
        }
    }

    fun cancel() {
        if (!active || cancelled.getAndSet(true)) return
        state = state.copy(stopping = true)
        val generationId = requestId
        cancellationWorker.execute {
            try { LocalInferenceNative.cancel(generationId) } catch (_: LinkageError) {
                // A missing adapter is reported by the generation worker.
            } catch (_: Exception) {
                // Terminal state is published only once the generation worker finishes.
            }
        }
    }

    private fun checkCancelled() {
        if (cancelled.get()) throw InterruptedException()
    }

    private fun publish(update: (InferenceState) -> InferenceState) {
        main.post { if (active) state = update(state) }
    }
}
