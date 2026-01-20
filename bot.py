import os
import pandas as pd
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

# === ЗАГРУЗКА ДАННЫХ ===
file_path = "Новая таблица.xlsx"
ingredients_df = pd.read_excel(file_path, sheet_name="Ингредиенты")
recipes_df = pd.read_excel(file_path, sheet_name="Рецепты")

user_state = {}

# === /start ===
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton(r["Название"], callback_data=r["RecipeID"])]
        for _, r in recipes_df.iterrows()
    ]
    await update.message.reply_text(
        "Выбери рецепт:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# === ВЫБОР РЕЦЕПТА ===
async def choose_recipe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    recipe_id = query.data
    user_state[query.from_user.id] = {"recipe_id": recipe_id}

    await query.message.reply_text("Введи вес партии (кг):")

# === ВВОД ВЕСА ===
async def calculate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id

    if user_id not in user_state:
        await update.message.reply_text("Нажми /start")
        return

    try:
        weight = float(update.message.text.replace(",", "."))
    except:
        await update.message.reply_text("Введи число, например 15")
        return

    recipe_id = user_state[user_id]["recipe_id"]
    recipe_name = recipes_df.loc[
        recipes_df["RecipeID"] == recipe_id, "Название"
    ].values[0]

    rows = ingredients_df[ingredients_df["RecipeID"] == recipe_id]

    text = f"📦 Партия: {weight} кг\n📘 Рецепт: {recipe_name}\n\n"
    total = 0

    for _, r in rows.iterrows():
        kg = (r["Грамм на 1 кг"] * weight) / 1000
        total += kg
        text += f"{r['Ингредиент']} — {kg:.2f} кг\n"

    text += f"\nИтого: {total:.2f} кг"

    keyboard = [[InlineKeyboardButton("↻ Посчитать ещё раз", callback_data="again")]]
    await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))

# === КНОПКА "ПОСЧИТАТЬ ЕЩЁ РАЗ" ===
async def again(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.message.reply_text("Введи новый вес партии (кг):")

# === ЗАПУСК ===
def main():
    app = ApplicationBuilder().token(os.getenv("BOT_TOKEN")).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(choose_recipe, pattern="^R"))
    app.add_handler(CallbackQueryHandler(again, pattern="again"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, calculate))

    app.run_polling()

if __name__ == "__main__":
    main()
