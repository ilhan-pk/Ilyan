package com.ilyan.agent

import android.content.Context
import android.net.Uri
import android.os.StatFs
import android.provider.OpenableColumns
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.withContext
import net.ladenthin.llama.GgufInspector
import java.io.BufferedInputStream
import java.io.DataInputStream
import java.io.File
import java.io.FileInputStream
import java.io.FileOutputStream
import java.io.IOException
import java.util.Locale
import java.util.concurrent.ConcurrentHashMap
import kotlin.coroutines.coroutineContext

/**
 * Manages app-private GGUF files (SAF import -> copy -> validate -> store).
 * Models live in filesDir/models so no storage permission is needed.
 */
class ModelRepository(private val context: Context) {
    private val appContext = context.applicationContext
    val modelsDir: File = File(appContext.filesDir, "models").apply { mkdirs() }
    private val cache = ConcurrentHashMap<String, Pair<Long, ModelInfo>>()

    suspend fun listModels(): List<ModelInfo> = withContext(Dispatchers.IO) {
        val files = modelsDir.listFiles { file ->
            file.isFile && file.name.lowercase(Locale.US).endsWith(".gguf")
        } ?: emptyArray()
        files.map { inspect(it) }.sortedByDescending { it.sizeBytes }
    }

    fun findModel(path: String?): ModelInfo? {
        if (path.isNullOrBlank()) return null
        val file = File(path)
        if (!file.exists() || !file.isFile) return null
        return try {
            inspect(file)
        } catch (_: Throwable) {
            null
        }
    }

    fun inspect(file: File): ModelInfo {
        val modified = file.lastModified()
        cache[file.absolutePath]?.let { (stamp, info) ->
            if (stamp == modified) return info
        }
        var architecture: String? = null
        var parameterCount: Long? = null
        var contextLength: Int? = null
        try {
            val metadata = GgufInspector.read(file.toPath())
            architecture = metadata.architecture.orElse(null)
            val params = metadata.parameterCount
            if (params.isPresent) parameterCount = params.asLong
            if (!architecture.isNullOrBlank()) {
                val ctx = metadata.getLong("$architecture.context_length")
                if (ctx.isPresent) contextLength = ctx.asLong.toInt()
            }
        } catch (_: Throwable) {
            // Header inspection is optional; the model loader still validates on load.
        }
        val info = ModelInfo(
            path = file.absolutePath,
            name = file.name.removeSuffix(".gguf").removeSuffix(".GGUF"),
            sizeBytes = file.length(),
            architecture = architecture,
            parameterCount = parameterCount,
            contextLength = contextLength
        )
        cache[file.absolutePath] = modified to info
        return info
    }

    suspend fun importModel(uri: Uri, onProgress: (Float) -> Unit): ModelInfo {
        return withContext(Dispatchers.IO) {
            val displayName = queryDisplayName(uri)
            val fileName = normalizeFileName(displayName)
            val declaredSize = querySize(uri)

            val available = StatFs(modelsDir.absolutePath).availableBytes
            val reserve = 64L * 1024L * 1024L
            if (declaredSize > 0 && available < declaredSize + reserve) {
                throw IOException(
                    "Not enough free space. Need about ${formatBytes(declaredSize + reserve)}, " +
                        "available ${formatBytes(available)}."
                )
            }

            var target = File(modelsDir, fileName)
            var counter = 2
            while (target.exists()) {
                val stem = fileName.removeSuffix(".gguf").removeSuffix(".GGUF")
                target = File(modelsDir, "$stem ($counter).gguf")
                counter++
            }

            val temp = File.createTempFile("ilyan-import-", ".part", modelsDir)
            try {
                val input = appContext.contentResolver.openInputStream(uri)
                    ?: throw IOException("Could not open the selected file.")
                BufferedInputStream(input).use { source ->
                    FileOutputStream(temp).use { sink ->
                        val buffer = ByteArray(1024 * 1024)
                        var copied = 0L
                        while (true) {
                            coroutineContext.ensureActive()
                            val read = source.read(buffer)
                            if (read <= 0) break
                            sink.write(buffer, 0, read)
                            copied += read
                            if (declaredSize > 0) {
                                onProgress((copied.toFloat() / declaredSize.toFloat()).coerceIn(0f, 1f))
                            }
                        }
                        sink.flush()
                    }
                }
                if (temp.length() <= 0L) throw IOException("The selected file is empty.")
                validateGgufHeader(temp)
                if (!temp.renameTo(target)) {
                    throw IOException("Could not save the imported model.")
                }
                onProgress(1f)
                cache.remove(target.absolutePath)
                inspect(target)
            } catch (t: Throwable) {
                temp.delete()
                target.delete()
                throw t
            }
        }
    }

    suspend fun deleteModel(info: ModelInfo) = withContext(Dispatchers.IO) {
        val file = File(info.path)
        if (file.exists() && file.parentFile?.absolutePath == modelsDir.absolutePath) {
            file.delete()
        }
        cache.remove(info.path)
    }

    private fun validateGgufHeader(file: File) {
        DataInputStream(BufferedInputStream(FileInputStream(file))).use { input ->
            val magic = ByteArray(4)
            input.readFully(magic)
            if (String(magic, Charsets.US_ASCII) != "GGUF") {
                throw IOException("This is not a GGUF model file.")
            }
            val version = Integer.reverseBytes(input.readInt())
            if (version !in 1..3) {
                throw IOException("Unsupported GGUF version $version.")
            }
        }
    }

    private fun normalizeFileName(rawDisplayName: String?): String {
        val original = rawDisplayName?.trim().orEmpty()
        val withExt = when {
            original.isEmpty() -> "imported-model.gguf"
            original.lowercase(Locale.US).endsWith(".gguf") -> original
            !original.contains('.') -> "$original.gguf"
            else -> throw IOException("Please choose a .gguf model file (got \"$original\").")
        }
        var safe = withExt.replace(Regex("""[\\/:*?"<>|]"""), "_").trim().trim('.')
        if (safe.isEmpty()) safe = "imported-model.gguf"
        if (!safe.lowercase(Locale.US).endsWith(".gguf")) safe += ".gguf"
        if (safe.length > 96) safe = safe.take(91) + ".gguf"
        return safe
    }

    private fun queryDisplayName(uri: Uri): String? {
        try {
            appContext.contentResolver.query(
                uri,
                arrayOf(OpenableColumns.DISPLAY_NAME),
                null,
                null,
                null
            )?.use { cursor ->
                if (cursor.moveToFirst()) {
                    val idx = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME)
                    if (idx >= 0 && !cursor.isNull(idx)) return cursor.getString(idx)
                }
            }
        } catch (_: Exception) {
            // Fall back to the URI's last path segment.
        }
        return uri.lastPathSegment?.substringAfterLast('/')
    }

    private fun querySize(uri: Uri): Long {
        try {
            appContext.contentResolver.query(
                uri,
                arrayOf(OpenableColumns.SIZE),
                null,
                null,
                null
            )?.use { cursor ->
                if (cursor.moveToFirst()) {
                    val idx = cursor.getColumnIndex(OpenableColumns.SIZE)
                    if (idx >= 0 && !cursor.isNull(idx)) return cursor.getLong(idx)
                }
            }
        } catch (_: Exception) {
            // Unknown size is allowed; copying still works.
        }
        return -1L
    }

    fun availableBytes(): Long = try {
        StatFs(modelsDir.absolutePath).availableBytes
    } catch (_: Throwable) {
        0L
    }

    companion object {
        fun formatBytes(bytes: Long): String {
            if (bytes < 1024) return "$bytes B"
            val kb = bytes / 1024.0
            if (kb < 1024) return String.format(Locale.US, "%.1f KB", kb)
            val mb = kb / 1024.0
            if (mb < 1024) return String.format(Locale.US, "%.1f MB", mb)
            return String.format(Locale.US, "%.2f GB", mb / 1024.0)
        }
    }
}
