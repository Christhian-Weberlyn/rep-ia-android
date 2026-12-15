# REP IA — APK Android (Chaquopy)

Empacota o app Python de `~/workspace/repia/app/` sem reescrever nada:
o Python 3.12 roda embutido no APK (Chaquopy 16.1.0), sobe o mesmo
servidor local da interface em `127.0.0.1:8765` numa thread, e a
`MainActivity` mostra a interface numa WebView. Só biblioteca padrão,
nenhuma dependência pip.

- `app/src/main/python/repia/` — cópia do pacote do app
- `app/src/main/python/android_main.py` — sobe `repia.interface.criar_servidor`
- `app/src/main/java/br/repia/app/MainActivity.java` — WebView + botão voltar
- ABI: `arm64-v8a` apenas (Python 3.12 no Chaquopy é só 64-bit);
  instala em praticamente qualquer Android de 2019 em diante.
  `minSdk 24`, `targetSdk 35`, applicationId `br.repia.app`, versão 2.5.

## Ambiente já preparado nesta máquina

- OpenJDK 17 instalado via apt
- Android SDK em `~/android-sdk` (platforms;android-35, build-tools;35.0.0,
  platform-tools) — montado manualmente a partir dos zips oficiais,
  porque o `sdkmanager` não autentica no proxy deste ambiente
- Gradle 8.9 em `~/tools/gradle-8.9`
- Proxy do Gradle configurado em `~/gradle-home/gradle.properties`
  (fora do workspace, contém credencial do proxy)

## Bloqueio atual e como destravar

O build para antes de compilar: o daemon do Gradle fala com o cliente
por TCP em loopback, e neste ambiente conexões TCP diretas de processos
Java estão negadas por permissão ("other_tcp: Deny"). Confirmado com
teste mínimo Java cliente/servidor em 127.0.0.1; o mesmo teste em
Python passa. Briefcase e Buildozer/Kivy caem no mesmo Gradle, então
não adianta trocar de ferramenta.

Destrave (ação do usuário): Muse → Settings → Permissions →
Direct network protocols → `other_tcp`: Deny → Ask (e aprovar quando
o build pedir).

## Build (depois do destrave)

```bash
cd ~/workspace/repia/android
TMPDIR=~/tmp GRADLE_USER_HOME=~/gradle-home \
JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64 ANDROID_HOME=~/android-sdk \
~/tools/gradle-8.9/bin/gradle assembleDebug --console=plain
```

APK gerado em `app/build/outputs/apk/debug/app-debug.apk`
(assinado com a chave debug; instalável direto, fora da Play Store).
Primeiro build baixa AGP 8.7.3, Chaquopy e o runtime Python 3.12
arm64 (~10 MB) do Maven Central/Google Maven pelo proxy.

Para atualizar o código Python no APK, recopiar o pacote antes do build:

```bash
cp -r ~/workspace/repia/app/repia app/src/main/python/
rm -rf app/src/main/python/repia/__pycache__
```
