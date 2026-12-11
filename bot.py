from telegram import Update
from telegram.ext import ApplicationBuilder, CallbackQueryHandler, ContextTypes, CommandHandler, MessageHandler
from telegram.ext import filters

from gpt import ChatGptService
from util import (load_message, send_text, send_image, show_main_menu,
                  default_callback_handler, load_prompt, send_text_buttons)

import credentials

chat_states = {}
gpt_services = {}
quiz_score = {}
language = {}
recommend_category = {}
recommend_dislike = {}
recommend_genre = {}
recommend_last = {}
resume_data = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    chat_states[update.effective_user.id] = "DEFAULT"
    print(chat_states)

    text = load_message('main')
    await send_image(update, context, 'main')
    await send_text(update, context, text)
    await show_main_menu(update, context, {
        'start': 'Головне меню',
        'random': 'Дізнатися випадковий цікавий факт 🧠',
        'gpt': 'Задати питання чату GPT 🤖',
        'talk': 'Поговорити з відомою особистістю 👤',
        'quiz': 'Взяти участь у квізі ❓',
        'translate': 'Перекладач',
        'recommend': 'Рекомендації',
        'resume': 'Допомога з резюме'
    })

async def random(update: Update, context: ContextTypes.DEFAULT_TYPE):

    chat_states[update.effective_user.id] = "RANDOM"
    print(chat_states)

    await send_image(update, context, 'random')
    text = load_message('random')
    await send_text(update, context, text)

    prompt = load_prompt('random')

    answer = await chat_gpt.send_question(prompt, "Дай факт")
    await send_text_buttons(update, context, answer, {
        "random_end": "Закінчити",
        "random_more": "Хочу ще факт"
    })

async def random_buttons_query_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):

    state = chat_states[update.effective_user.id]

    if not update.callback_query:
        return
    if state != "RANDOM":
        return

    if update.callback_query.data == "random_end":
        await start(update, context)
    elif update.callback_query.data == "random_more":
        await random(update, context)

#gpt mode
async def gpt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_states[update.effective_user.id] = "GPT"
    await send_image(update, context, "gpt")
    await send_text(update, context, load_message("gpt"))
    gpt_services[update.effective_user.id] = ChatGptService(credentials.ChatGPT_TOKEN)

async def plain_text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if chat_states[update.effective_user.id] == "GPT":
        response = await gpt_services[update.effective_user.id].add_message(update.message.text)
        await send_text(update, context, response)
    elif chat_states[update.effective_user.id] == "TALK":
        response = await gpt_services[update.effective_user.id].add_message(update.message.text)
        await send_text_buttons(update, context, response, {
            "talk_end": "Закінчити"
        })
    elif chat_states[update.effective_user.id] == "QUIZ":
        response = await gpt_services[update.effective_user.id].add_message(update.message.text)
        if "Правильно" in response:
            quiz_score[update.effective_user.id] += 1
        await send_text_buttons(update, context,f"{response}\n\nПравильних відповідей: {quiz_score[update.effective_user.id]}", {
            "quiz_more": "Ще питання",
            "quiz_change": "Змінити тему",
            "quiz_end": "Закінчити"
         })
    elif chat_states[update.effective_user.id] == "TRANSLATE":
        if not language.get(update.effective_user.id):
            await send_text_buttons(update, context, "Спочатку оберіть мову, на яку потрібно перекласти текст:", {
                "translate_en": "Англійська",
                "translate_uk": "Українська",
                "translate_de": "Німецька",
                "translate_pl": "Польська",
            })
            return

        response = await gpt_services[update.effective_user.id].send_question(
            f"Переклади текст на мову: {language.get(update.effective_user.id)}",
            update.message.text
        )
        await send_text_buttons(update, context, response, {
            "translate_change": "Змінити мову",
            "translate_end": "Закінчити"
        })

    elif chat_states[update.effective_user.id] == "RECOMMEND":
        if not recommend_category.get(update.effective_user.id):
            await send_text_buttons(update, context, "Спочатку оберіть категорію рекомендацій:", {
                "recommend_movies": "Фільми",
                "recommend_books": "Книги",
                "recommend_music": "Музика"
            })
            return

        if update.message and update.message.text:
            recommend_genre[update.effective_user.id] = update.message.text

        genre = recommend_genre.get(update.effective_user.id)
        disliked = recommend_dislike.get(update.effective_user.id, [])
        disliked_text = f" Не пропонуй: {', '.join(disliked)}." if disliked else ""

        response = await gpt_services[update.effective_user.id].send_question(
            f"Запропонуй варіант у категорії '{recommend_category[update.effective_user.id]}' та жанрі '{genre}'.{disliked_text}", genre
        )
        recommend_last[update.effective_user.id] = response

        await send_text_buttons(update, context, response, {
            "recommend_dislike": "Не подобається",
            "recommend_end": "Закінчити"
        })

    elif chat_states[update.effective_user.id] == "RESUME":
        if "education" not in resume_data[update.effective_user.id]:
            resume_data[update.effective_user.id]["education"] = update.message.text
            await send_text(update, context, "Напиши інформацію про свій досвід роботи:")

        elif "experience" not in resume_data[update.effective_user.id]:
            resume_data[update.effective_user.id]["experience"] = update.message.text
            await send_text(update, context, "Напиши свої навички:")

        else:
            resume_data[update.effective_user.id]["skills"] = update.message.text
            response = await gpt_services[update.effective_user.id].add_message(
                f"Освіта: {resume_data[update.effective_user.id]['education']}\n"
                f"Досвід роботи: {resume_data[update.effective_user.id]['experience']}\n"
                f"Навички: {resume_data[update.effective_user.id]['skills']}"
            )
            resume_data[update.effective_user.id] = {}
            await send_text(update, context, response)

async def talk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_states[update.effective_user.id] = "TALK"
    await send_image(update, context, "talk")
    await send_text(update, context, load_message("talk"))
    await send_text_buttons(update, context, "Оберіть співрозмовника:", {
        "talk_cobain": "Курт Кобейн",
        "talk_hawking": "Стівен Гокінг",
        "talk_nietzsche": "Фрідріх Ніцше",
        "talk_queen": "Королева Єлизавета",
        "talk_tolkien": "Джон Толкін",
    })

async def talk_buttons_query_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):

    state = chat_states[update.effective_user.id]

    if not update.callback_query:
        return
    if state != "TALK":
        return

    if update.callback_query.data == "talk_end":
        await start(update, context)
        return
    gpt_services[update.effective_user.id] = ChatGptService(credentials.ChatGPT_TOKEN)
    gpt_services[update.effective_user.id].set_prompt(load_prompt(update.callback_query.data))
    await send_image(update, context, update.callback_query.data)
    await send_text(update, context, "Можеш почати діалог")

async def quiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_states[update.effective_user.id] = "QUIZ"
    quiz_score[update.effective_user.id] = 0
    await send_image(update, context, "quiz")
    await send_text(update, context, load_message("quiz"))
    await send_text_buttons(update, context, "Оберіть тему:", {
        "quiz_prog": "Програмування",
        "quiz_math": "Математика",
        "quiz_biology": "Біологія",
    })

async def quiz_buttons_query_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    state = chat_states[update.effective_user.id]
    if not update.callback_query:
        return
    if state != "QUIZ":
        return
    if update.callback_query.data == "quiz_end":
        await start(update, context)
        return
    if update.callback_query.data == "quiz_change":
        await send_text_buttons(update, context, "Оберіть тему:", {
            "quiz_prog": "Програмування",
            "quiz_math": "Математика",
            "quiz_biology": "Біологія",
        })
        return
    if update.callback_query.data == "quiz_more":
        question = await gpt_services[update.effective_user.id].add_message("quiz_more")
        await send_text(update, context, question)
        return
    gpt_services[update.effective_user.id] = ChatGptService(credentials.ChatGPT_TOKEN)
    gpt_services[update.effective_user.id].set_prompt(load_prompt("quiz"))
    question = await gpt_services[update.effective_user.id].add_message(update.callback_query.data)
    await send_text(update, context, question)

async def translate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_states[update.effective_user.id] = "TRANSLATE"
    await send_text_buttons(update, context, "Оберіть мову, на яку треба перекласти текст:", {
        "translate_en": "Англійська",
        "translate_uk": "Українська",
        "translate_de": "Німецька",
        "translate_pl": "Польська",
    })
    gpt_services[update.effective_user.id] = ChatGptService(credentials.ChatGPT_TOKEN)

async def translate_buttons_query_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    state = chat_states[update.effective_user.id]
    if not update.callback_query:
        return
    if state != "TRANSLATE":
        return
    if update.callback_query.data == "translate_end":
        await start(update, context)
        return
    if update.callback_query.data == "translate_change":
        await send_text_buttons(update, context, "Оберіть мову, на яку потрібно перекласти текст:", {
            "translate_en": "Англійська",
            "translate_uk": "Українська",
            "translate_de": "Німецька",
            "translate_pl": "Польська",
        })
        return

    languages = {
        "translate_en": "англійську",
        "translate_uk": "українську",
        "translate_de": "німецьку",
        "translate_pl": "польську",
    }
    if update.callback_query.data in languages:
        language[update.effective_user.id] = languages[update.callback_query.data]
        await send_text(update, context,f"Обрано мову: {languages[update.callback_query.data]}. Надішли текст для перекладу:")

async def recommend(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_states[update.effective_user.id] = "RECOMMEND"
    await send_text_buttons(update, context, "Оберіть категорію рекомендацій:", {
        "recommend_movies": "Фільми",
        "recommend_books": "Книги",
        "recommend_music": "Музика"
    })
    gpt_services[update.effective_user.id] = ChatGptService(credentials.ChatGPT_TOKEN)

async def recommend_buttons_query_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    state = chat_states.get(update.effective_user.id)
    if not update.callback_query:
        return
    if state != "RECOMMEND":
        return
    if update.callback_query.data == "recommend_end":
        await start(update, context)
        return
    if update.callback_query.data == "recommend_dislike":
        if recommend_last.get(update.effective_user.id):
            recommend_dislike.setdefault(update.effective_user.id, []).append(recommend_last[update.effective_user.id])
        await plain_text_handler(update, context)
        return

    categories = {
        "recommend_movies": "фільми",
        "recommend_books": "книги",
        "recommend_music": "музика",
    }
    if update.callback_query.data in categories:
        recommend_category[update.effective_user.id] = categories[update.callback_query.data]
        recommend_dislike[update.effective_user.id] = []
        await send_text(update, context, f"Обрано категорію: {categories[update.callback_query.data]}. Який жанр цікавить?")

async def resume(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_states[update.effective_user.id] = "RESUME"
    resume_data[update.effective_user.id] = {}
    gpt_services[update.effective_user.id] = ChatGptService(credentials.ChatGPT_TOKEN)
    gpt_services[update.effective_user.id].set_prompt(load_prompt('resume'))
    await send_text(update, context, "Напиши про свою освіту:")

chat_gpt = ChatGptService(credentials.ChatGPT_TOKEN)
app = ApplicationBuilder().token(credentials.BOT_TOKEN).build()

# Зареєструвати обробник команди можна так:
app.add_handler(CommandHandler('start', start))
app.add_handler(CommandHandler('random', random))
app.add_handler(CommandHandler('gpt', gpt))
app.add_handler(CommandHandler('talk', talk))
app.add_handler(CommandHandler('quiz', quiz))
app.add_handler(CommandHandler('translate', translate))
app.add_handler(CommandHandler('recommend', recommend))
app.add_handler(CommandHandler('resume', resume))

app.add_handler(MessageHandler(filters.TEXT, plain_text_handler))

# Зареєструвати обробник колбеку можна так:
app.add_handler(CallbackQueryHandler(random_buttons_query_handler, pattern='^random_.*'))
app.add_handler(CallbackQueryHandler(talk_buttons_query_handler, pattern='^talk_.*'))
app.add_handler(CallbackQueryHandler(quiz_buttons_query_handler, pattern='^quiz_.*'))
app.add_handler(CallbackQueryHandler(translate_buttons_query_handler, pattern='^translate_.*'))
app.add_handler(CallbackQueryHandler(recommend_buttons_query_handler, pattern='^recommend_.*'))
app.add_handler(CallbackQueryHandler(default_callback_handler))
app.run_polling()
