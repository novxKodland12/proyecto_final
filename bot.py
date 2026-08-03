import os
import random
import asyncio
import discord
from discord.ext import commands
from dotenv import load_dotenv
from deep_translator import GoogleTranslator
import edge_tts


load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")

VOZ_INGLES = "en-US-JennyNeural"

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

juegos_activos = {}
continuar_juego = {}
contador_preguntas = {}
id_pregunta_actual = {}

DATOS_CURIOSOS = [
    "Honey never spoils. Archaeologists have found pots of honey in ancient Egyptian tombs that are over 3000 years old and still edible.",
    "Bananas are berries, but strawberries are not.",
    "Octopuses have three hearts and blue blood.",
    "A group of flamingos is called a flamboyance.",
    "The Eiffel Tower can grow taller in summer due to heat expansion.",
    "Sharks existed before trees appeared on Earth.",
    "A day on Venus is longer than a year on Venus.",
    "Wombat poop is cube-shaped.",
    "The shortest war in history lasted only 38 minutes.",
    "Sea otters hold hands while sleeping so they don't drift apart.",
]

PALABRAS_JUEGO = {
    "facil": {
        "casa": "house",
        "perro": "dog",
        "gato": "cat",
        "agua": "water",
        "libro": "book",
        "sol": "sun",
        "luna": "moon",
        "mesa": "table",
        "silla": "chair",
        "puerta": "door",
        "flor": "flower",
        "arbol": "tree",
        "manzana": "apple",
        "leche": "milk",
        "pan": "bread",
    },
    "medio": {
        "amigo": "friend",
        "escuela": "school",
        "trabajo": "work",
        "ciudad": "city",
        "comida": "food",
        "familia": "family",
        "dinero": "money",
        "tiempo": "time",
        "viaje": "trip",
        "musica": "music",
        "pelicula": "movie",
        "cocina": "kitchen",
        "playa": "beach",
        "invierno": "winter",
        "verano": "summer",
    },
    "dificil": {
        "desarrollo": "development",
        "conocimiento": "knowledge",
        "responsabilidad": "responsibility",
        "ambiente": "environment",
        "gobierno": "government",
        "inteligencia": "intelligence",
        "investigacion": "research",
        "seguridad": "security",
        "economia": "economy",
        "tecnologia": "technology",
        "sostenibilidad": "sustainability",
        "consciencia": "awareness",
        "infraestructura": "infrastructure",
        "negociacion": "negotiation",
        "productividad": "productivity",
    },
}

EMOJI_DIFICULTAD = {
    "facil": "🟢",
    "medio": "🟡",
    "dificil": "🔴",
}

TIEMPO_DIFICULTAD = {
    "facil": 10,
    "medio": 8,
    "dificil": 5,
}

MAX_PREGUNTAS = {
    "facil": 4,
    "medio": 5,
    "dificil": 6,
}

SALUDOS = [
    "¡Hola! 👋 Soy tu bot de inglés, listo para ayudarte a practicar.",
    "¡Hey! 😄 Qué bueno verte por aquí.",
    "¡Buenas! 🙌 ¿Listo para aprender un poco de inglés hoy?",
    "¡Hola, hola! ✨ Aquí estoy para lo que necesites.",
    "¡Qué tal! 🚀 Vamos a practicar inglés juntos.",
    "¡Saludos! 🌟 Tu bot favorito ya está en línea.",
    "¡Hola! 🎉 Encantado de ayudarte con tu inglés.",
    "¡Ey, bienvenido! 🙋 Aquí para traducir, jugar y más.",
    "¡Hola de nuevo! 😊 ¿En qué te ayudo hoy?",
    "¡Buen día! ☀️ Listo para traducir o jugar, tú decides.",
]

LISTA_COMANDOS = (
    "**📋 Comandos disponibles:**\n"
    "`!hola` — Saludo y lista de comandos\n"
    "`!es2en <texto>` — Traduce de español a inglés\n"
    "`!en2es <texto>` — Traduce de inglés a español\n"
    "`!dato` — Envía un dato curioso en inglés (texto + audio)\n"
    "`!juego` — Inicia el juego con dificultad al azar\n"
    "`!juego facil` — Juego nivel fácil 🟢 (10 segundos)\n"
    "`!juego medio` — Juego nivel medio 🟡 (8 segundos)\n"
    "`!juego dificil` — Juego nivel difícil 🔴 (5 segundos)\n"
    "`!parar` — Detiene el juego en curso"
)


def traducir_texto(texto, idioma_origen="es", idioma_destino="en"):
    texto = texto.strip()
    if not texto:
        return "⚠️ No escribiste ningún texto para traducir."

    try:
        traduccion = GoogleTranslator(
            source=idioma_origen, target=idioma_destino
        ).translate(texto)
        return traduccion
    except Exception as error:
        return f"⚠️ Ocurrió un error al traducir: {error}"


def obtener_saludo():
    return random.choice(SALUDOS)


def obtener_dato_curioso():
    return random.choice(DATOS_CURIOSOS)


async def generar_audio(texto, nombre_archivo="salida.mp3", voz=VOZ_INGLES):
    comunicador = edge_tts.Communicate(texto, voz)
    await comunicador.save(nombre_archivo)
    return nombre_archivo


def nueva_pregunta_juego(dificultad=None):
    if dificultad not in PALABRAS_JUEGO:
        dificultad = random.choice(list(PALABRAS_JUEGO.keys()))

    palabra_es = random.choice(list(PALABRAS_JUEGO[dificultad].keys()))
    palabra_en = PALABRAS_JUEGO[dificultad][palabra_es]
    return dificultad, palabra_es, palabra_en


async def iniciar_pregunta(canal, dificultad=None):
    dificultad_elegida, palabra_es, palabra_en = nueva_pregunta_juego(dificultad)
    juegos_activos[canal.id] = {
        "palabra": palabra_en,
        "dificultad": dificultad_elegida,
    }

    id_pregunta_actual[canal.id] = id_pregunta_actual.get(canal.id, 0) + 1
    id_actual = id_pregunta_actual[canal.id]

    contador_preguntas[canal.id] = contador_preguntas.get(canal.id, 0) + 1
    numero_pregunta = contador_preguntas[canal.id]
    maximo = MAX_PREGUNTAS[dificultad_elegida]

    limite = TIEMPO_DIFICULTAD[dificultad_elegida]
    emoji = EMOJI_DIFICULTAD[dificultad_elegida]
    await canal.send(
        f"🎮 {emoji} Dificultad **{dificultad_elegida}** "
        f"(Pregunta {numero_pregunta}/{maximo}) — "
        f"¿Cómo se dice **'{palabra_es}'** en inglés? "
        f"Tienes {limite} segundos "
        f"(Escribe tu respuesta directamente en el chat)"
    )

    bot.loop.create_task(
        contar_tiempo(canal, canal.id, limite, dificultad_elegida, id_actual)
    )


async def continuar_o_terminar(canal, dificultad):
    canal_id = canal.id
    maximo = MAX_PREGUNTAS[dificultad]

    if contador_preguntas.get(canal_id, 0) >= maximo:
        continuar_juego[canal_id] = False
        contador_preguntas[canal_id] = 0
        await canal.send(
            f"🏁 ¡Juego terminado! Completaste las {maximo} preguntas de "
            f"dificultad **{dificultad}**. Escribe `!juego` para jugar de nuevo."
        )
    elif continuar_juego.get(canal_id):
        await iniciar_pregunta(canal, dificultad)


async def contar_tiempo(canal, canal_id, limite, dificultad, id_actual):
    for numero in range(1, limite + 1):
        await asyncio.sleep(1)

        if canal_id not in juegos_activos or id_pregunta_actual.get(canal_id) != id_actual:
            return

        await canal.send(str(numero))

    if canal_id not in juegos_activos or id_pregunta_actual.get(canal_id) != id_actual:
        return

    if canal_id in juegos_activos:
        palabra_correcta = juegos_activos[canal_id]["palabra"]
        del juegos_activos[canal_id]
        await canal.send(
            f"⏰ ¡Se acabó el tiempo! La respuesta era **'{palabra_correcta}'**"
        )

        if continuar_juego.get(canal_id):
            await continuar_o_terminar(canal, dificultad)


@bot.event
async def on_ready():
    print(f"✅ Bot conectado como {bot.user}")

    for servidor in bot.guilds:
        canal_texto = discord.utils.find(
            lambda c: c.permissions_for(servidor.me).send_messages,
            servidor.text_channels,
        )
        if canal_texto is not None:
            saludo = obtener_saludo()
            await canal_texto.send(f"{saludo}\n\n{LISTA_COMANDOS}")


@bot.command(name="hola")
async def hola(ctx):
    saludo = obtener_saludo()
    await ctx.send(f"{saludo}\n\n{LISTA_COMANDOS}")


@bot.command(name="es2en")
async def es2en(ctx, *, texto):
    resultado = traducir_texto(texto, "es", "en")
    await ctx.send(f"➡️ {resultado}")


@bot.command(name="en2es")
async def en2es(ctx, *, texto):
    resultado = traducir_texto(texto, "en", "es")
    await ctx.send(f"➡️ {resultado}")


@bot.command(name="dato")
async def dato(ctx):
    texto = obtener_dato_curioso()
    await ctx.send(f"🧠 **Curious fact:** {texto}")

    nombre_archivo = f"dato_{ctx.message.id}.mp3"
    await generar_audio(texto, nombre_archivo)

    await ctx.send(file=discord.File(nombre_archivo))
    os.remove(nombre_archivo)


@bot.command(name="juego")
async def juego(ctx, dificultad: str = None):
    if dificultad is not None:
        dificultad = dificultad.strip().lower()

    continuar_juego[ctx.channel.id] = True
    contador_preguntas[ctx.channel.id] = 0
    await iniciar_pregunta(ctx.channel, dificultad)


@bot.command(name="parar")
async def parar(ctx):
    canal_id = ctx.channel.id
    continuar_juego[canal_id] = False
    contador_preguntas[canal_id] = 0

    if canal_id in juegos_activos:
        del juegos_activos[canal_id]
        await ctx.send("🛑 Juego detenido.")
    else:
        await ctx.send("ℹ️ No hay ningún juego activo en este canal.")


@bot.event
async def on_message(mensaje):
    if mensaje.author == bot.user:
        return

    canal_id = mensaje.channel.id
    if canal_id in juegos_activos:
        juego_actual = juegos_activos[canal_id]
        respuesta_correcta = juego_actual["palabra"]
        respuesta_usuario = mensaje.content.strip().lower()

        if respuesta_usuario == respuesta_correcta.lower():
            emoji = EMOJI_DIFICULTAD[juego_actual["dificultad"]]
            dificultad_actual = juego_actual["dificultad"]
            await mensaje.channel.send(
                f"✅ ¡Correcto! {emoji} Bien hecho 🎉"
            )
            del juegos_activos[canal_id]

            if continuar_juego.get(canal_id):
                await continuar_o_terminar(mensaje.channel, dificultad_actual)

    await bot.process_commands(mensaje)


if __name__ == "__main__":
    bot.run(TOKEN)
