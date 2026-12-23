package com.ilyan.agent

import android.app.Application

/** Holds the application context for lazily started native runtimes. */
class IlyanApplication : Application() {
    override fun onCreate() {
        super.onCreate()
        instance = this
    }

    companion object {
        lateinit var instance: IlyanApplication
            private set
    }
}
