import java.util.Properties

plugins {
    id("com.android.application") // Kotlin is built into AGP 9
}

/** Copies the Vite build (dist/) to assets/www through a generated asset source directory. */
abstract class CopyWebAssetsTask : DefaultTask() {
    @get:InputFiles
    @get:PathSensitive(PathSensitivity.RELATIVE)
    abstract val webDist: ConfigurableFileCollection

    @get:Internal
    abstract val webDistDir: DirectoryProperty

    @get:OutputDirectory
    abstract val outputDir: DirectoryProperty

    @get:Inject
    abstract val fs: FileSystemOperations

    @TaskAction
    fun copy() {
        val dist = webDistDir.get().asFile
        if (!dist.resolve("index.html").isFile) {
            throw GradleException("No web build at $dist (index.html missing). Run `npm run build` first.")
        }
        fs.sync {
            from(dist) { exclude("**/*.map", "**/.DS_Store") }
            into(outputDir.get().dir("www"))
        }
    }
}

// Default: <repo>/dist. Override with -PwebDist=/absolute/path (used for shell tests).
val webDistPath: Provider<String> = providers.gradleProperty("webDist")
val webDistDirectory = layout.dir(webDistPath.map { file(it) })
    .orElse(layout.projectDirectory.dir("../../dist"))

val keystorePropsFile = rootProject.file("keystore.properties")
val keystoreProps = Properties().apply {
    if (keystorePropsFile.isFile) keystorePropsFile.inputStream().use { load(it) }
}

android {
    namespace = "ch.maind.neon402"
    compileSdk {
        version = release(37) { minorApiLevel = 2 }
    }
    buildToolsVersion = "37.0.0"

    defaultConfig {
        applicationId = "ch.maind.neon402"
        minSdk = 29
        targetSdk = 37
        versionCode = 8
        versionName = "1.5.0"
    }

    androidResources {
        // already compressed formats are stored as-is
        noCompress += listOf("webp", "ktx2", "ogg", "mp3", "m4a", "png", "jpg")
        localeFilters += listOf("en", "de")
    }

    signingConfigs {
        if (keystorePropsFile.isFile) {
            create("release") {
                storeFile = file(keystoreProps.getProperty("storeFile"))
                storePassword = keystoreProps.getProperty("storePassword")
                keyAlias = keystoreProps.getProperty("keyAlias")
                keyPassword = keystoreProps.getProperty("keyPassword")
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
            signingConfig = signingConfigs.findByName("release")
        }
    }

    buildFeatures {
        buildConfig = true
    }

    testOptions {
        unitTests.isIncludeAndroidResources = true
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

androidComponents {
    onVariants { variant ->
        val task = tasks.register<CopyWebAssetsTask>("copy${variant.name.replaceFirstChar { it.uppercase() }}WebAssets") {
            webDistDir.set(webDistDirectory)
            webDist.from(webDistDirectory)
        }
        variant.sources.assets?.addGeneratedSourceDirectory(task, CopyWebAssetsTask::outputDir)
    }
}

dependencies {
    implementation("androidx.activity:activity-ktx:1.13.1")
    implementation("androidx.core:core-ktx:1.20.0")
    implementation("androidx.core:core-splashscreen:1.2.0")
    implementation("androidx.webkit:webkit:1.18.0")

    testImplementation("junit:junit:4.13.2")
    testImplementation("androidx.test:core:1.7.0")
    testImplementation("org.robolectric:robolectric:4.18.1")
}
