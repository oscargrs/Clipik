# youtubedl-android usa Jackson/reflexão para ler as respostas do yt-dlp
-keep class com.yausername.** { *; }
-keep class com.fasterxml.jackson.** { *; }
# commons-compress registra os "extra fields" do zip por reflexão (usado para extrair o Python)
-keep class org.apache.commons.compress.** { *; }
-keep class org.apache.commons.io.** { *; }
-keepattributes *Annotation*, Signature, InnerClasses, EnclosingMethod
-dontwarn com.fasterxml.jackson.**
-dontwarn org.apache.commons.**
-dontwarn java.beans.**
