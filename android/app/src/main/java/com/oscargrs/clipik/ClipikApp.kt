package com.oscargrs.clipik

import android.app.Application

class ClipikApp : Application() {
    override fun onCreate() {
        super.onCreate()
        Engine.start(this)
    }
}
