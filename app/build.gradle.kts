plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}
android {
    namespace = "uz.turfa.narx"
    compileSdk = 35
    defaultConfig {
        applicationId = "uz.turfa.narx"
        minSdk = 24
        targetSdk = 35
        // Versiya GitHub Actions run raqamidan: reliz v1.N bilan bir xil (ilova ichidagi yangilanish shunga qaraydi)
        val run = System.getenv("APP_VERSION")?.toIntOrNull() ?: 1
        versionCode = run
        versionName = "1.$run"
        // Virtual telefon sinovi: bitta umumiy APK (x86_64 bilan). Oddiy yig'ishda protsessor bo'yicha alohida APK'lar (pastdagi splits).
        if (System.getenv("UI_TEST") == "1") ndk { abiFilters += listOf("arm64-v8a", "armeabi-v7a", "x86_64") }
        // Rasm yuklash kaliti: GitHub Actions'da RASM_KEY secret'dan hosil qilinadi, kodda saqlanmaydi
        buildConfigField("String", "RASM_APP_KEY", "\"${System.getenv("RASM_APP_KEY") ?: ""}\"")
    }
    // Har protsessorga alohida APK: zamonaviy telefon (arm64) faqat o'ziga keraklisini yuklaydi — APK ~2 barobar kichik.
    splits {
        abi {
            isEnable = System.getenv("UI_TEST") != "1"
            reset()
            include("arm64-v8a", "armeabi-v7a")
            isUniversalApk = false
        }
    }
    // Doimiy imzo: app/turfa.jks (yig'ishda shifrdan ochiladi). Bo'lmasa — debug (faqat sinov uchun).
    val ksFile = file("turfa.jks")
    val ksPass = System.getenv("KS_PASS")
    signingConfigs {
        create("turfa") {
            if (ksFile.exists() && ksPass != null) {
                storeFile = ksFile; storePassword = ksPass
                keyAlias = "turfa"; keyPassword = ksPass
            }
        }
    }
    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = if (ksFile.exists() && ksPass != null) signingConfigs.getByName("turfa")
                else signingConfigs.getByName("debug")
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
    buildFeatures { buildConfig = true }
    // Model faylini siqmasdan saqlash (MediaPipe uni to'g'ridan-to'g'ri o'qiydi)
    androidResources { noCompress += "tflite" }
}
dependencies {
    implementation("com.google.mlkit:text-recognition:16.0.1")
    implementation("com.google.mlkit:barcode-scanning:17.3.0")                    // shtrix-kod: rasmdan (internetsiz)
    implementation("com.google.android.gms:play-services-code-scanner:16.1.0")   // shtrix-kod: jonli skaner
    implementation("com.google.mediapipe:tasks-vision:0.10.14")
    implementation("androidx.core:core:1.13.1")
}
