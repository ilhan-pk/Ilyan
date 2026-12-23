package com.ilyan.agent

/**
 * Bridge to the embedded CPython runtime (Chaquopy). Python is started lazily
 * the first time the python tool is called so normal app startup stays fast.
 */
object PythonBridge {
    private var ready = false

    @Synchronized
    private fun ensureStarted(): Boolean {
        if (ready) return true
        return try {
            if (!com.chaquo.python.Python.isStarted()) {
                com.chaquo.python.Python.start(
                    com.chaquo.python.android.AndroidPlatform(IlyanApplication.instance)
                )
            }
            ready = true
            true
        } catch (_: Throwable) {
            false
        }
    }

    fun run(code: String, timeoutSeconds: Int = 8): String {
        if (code.isBlank()) return "Error: empty code"
        if (code.length > 8000) return "Error: code is too long"
        return try {
            if (!ensureStarted()) {
                return "Error: Python runtime could not start on this device."
            }
            val module = com.chaquo.python.Python.getInstance().getModule("ilyan_python")
            module.callAttr(
                "run_code",
                code,
                timeoutSeconds.toDouble()
            ).toString().ifBlank { "(no output)" }
        } catch (t: Throwable) {
            "Error: ${t.message ?: t.javaClass.simpleName}"
        }
    }
}
