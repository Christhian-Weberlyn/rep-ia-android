# Gerar o APK do REP-IA online (GitHub Actions)

O build local está bloqueado por permissão de rede do ambiente, e não
existe Android Studio online oficial do Google. O caminho real e
gratuito é o GitHub Actions: o servidor do GitHub compila o projeto
(Gradle + Chaquopy, Python embutido) e entrega o APK pronto para baixar.
O workflow já está pronto em `.github/workflows/build-apk.yml`.
Sobre o Visual Studio / VS Code: ele edita o código, mas quem compila
Android é o Gradle com o SDK; sozinho, o VS Code não gera o APK.

## Passo a passo (poucos cliques, na conta do Christhian)

1. Entrar em github.com com a própria conta (criar conta gratuita se
   ainda não tiver). Ninguém deve criar conta em nome dele nem pedir
   a senha dele.
2. Criar um repositório novo, por exemplo `rep-ia-android`
   (pode ser privado).
3. Na página do repositório vazio, clicar em
   "uploading an existing file" e arrastar **o conteúdo** do zip
   `rep-ia-android.zip` (descompactado), incluindo a pasta oculta
   `.github`. Confirmar com "Commit changes".
   - Atenção: se a pasta `.github` não subir pelo arrastar, criar o
     arquivo manualmente no site: "Add file" → "Create new file",
     nome `.github/workflows/build-apk.yml`, e colar o conteúdo do
     arquivo de mesmo nome que vai no zip.
4. Abrir a aba **Actions** do repositório. O workflow
   "Build REP-IA APK" roda sozinho no push; se não rodar, clicar
   nele e em "Run workflow".
5. Quando o job ficar verde, abrir a execução e baixar o artefato
   **rep-ia-apk** no fim da página. Dentro vem `app-debug.apk`.
6. Passar o `app-debug.apk` para o celular e instalar
   (Android pede permitir instalação de fonte desconhecida uma vez).
   Funciona em Android arm64 de 2019 em diante (minSdk 24).

## Se der erro

- Erro de Python/buildPython: o workflow já instala Python 3.12;
  conferir se o passo "Python 3.12" rodou antes do build.
- Qualquer outro erro: copiar o log do passo "Build APK debug" e
  trazer para ajuste do projeto; não é preciso mexer em senha nem
  em configuração da conta.

## Alternativa sem GitHub

Em qualquer computador com Android Studio ou só JDK 17 + Android SDK,
descompactar o zip e rodar `gradle assembleDebug` (Gradle 8.9).
O APK sai em `app/build/outputs/apk/debug/app-debug.apk`.
