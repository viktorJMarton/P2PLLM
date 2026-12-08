package org.p2pai.app

import java.io.File
import java.io.IOException
import java.io.InputStream
import java.security.MessageDigest

internal enum class AssetReadPass { CHECK_CACHE, COPY, VERIFY_COPY }

// These slots represent work, not the share of bytes already trusted. Reserve
// space to recopy a same-size cache entry if its initial digest doesn't match.
internal class LocalModelPreparationProgress(private val emit: (Int) -> Unit) {
    private var last = 0

    fun onBytes(base: Int, weight: Int, pass: AssetReadPass, done: Long, size: Long) {
        // Leave the asset's final point to successful validation and install.
        val next = base + (weight.toLong() * (pass.ordinal * size + done) / (3 * size))
            .toInt().coerceAtMost(weight - 1)
        advance(next)
    }

    fun assetReady(base: Int, weight: Int) = advance(base + weight)

    private fun advance(next: Int) {
        if (next <= last) return
        last = next
        emit(next)
    }
}

internal fun prepareLocalModelAsset(
    directory: File,
    name: String,
    size: Long,
    sha256: String,
    base: Int,
    weight: Int,
    progress: LocalModelPreparationProgress,
    checkCancelled: () -> Unit,
    openAsset: () -> InputStream,
): File {
    checkCancelled()
    val destination = File(directory, name)
    val partial = File(directory, "$name.partial")
    if (partial.exists() && !partial.delete()) throw IOException()

    fun digest(file: File, pass: AssetReadPass): String {
        val hash = MessageDigest.getInstance("SHA-256")
        file.inputStream().use { input ->
            val buffer = ByteArray(1024 * 1024)
            var read = 0L
            while (true) {
                checkCancelled()
                val count = input.read(buffer)
                if (count < 0) break
                read += count
                if (read > size) throw IOException()
                hash.update(buffer, 0, count)
                progress.onBytes(base, weight, pass, read, size)
            }
            if (read != size) throw IOException()
        }
        return hash.digest().joinToString("") { "%02x".format(it) }
    }

    if (destination.isFile && destination.length() == size &&
        digest(destination, AssetReadPass.CHECK_CACHE) == sha256
    ) {
        checkCancelled()
        progress.assetReady(base, weight)
        return destination
    }
    if (destination.exists() && !destination.delete()) throw IOException()
    try {
        openAsset().use { input ->
            partial.outputStream().use { output ->
                val buffer = ByteArray(1024 * 1024)
                var copied = 0L
                while (true) {
                    checkCancelled()
                    val count = input.read(buffer)
                    if (count < 0) break
                    copied += count
                    if (copied > size) throw IOException()
                    output.write(buffer, 0, count)
                    progress.onBytes(base, weight, AssetReadPass.COPY, copied, size)
                }
                if (copied != size) throw IOException()
                output.fd.sync()
            }
        }
        if (digest(partial, AssetReadPass.VERIFY_COPY) != sha256) throw IOException()
        checkCancelled()
        if (!partial.renameTo(destination)) throw IOException()
        progress.assetReady(base, weight)
        return destination
    } finally {
        if (partial.exists()) partial.delete()
    }
}
