from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot import SUPPORT_CHAT_LINK
from bot.core.context import get_user_lang
from bot.core.messages import Messages as tr  # noqa: N813 - Common i18n pattern


@Client.on_message(filters.private & filters.incoming & filters.command(['start']), group=2)
async def _start(client, message):
    user_id = message.from_user.id
    lang = get_user_lang(user_id)

    await client.send_message(
        chat_id=message.chat.id,
        text=tr.start_msg(message.from_user.mention, lang=lang),
        reply_to_message_id=message.id,
    )


@Client.on_message(filters.private & filters.incoming & filters.command(['help']), group=2)
async def _help(client, message):
    user_id = message.from_user.id
    lang = get_user_lang(user_id)

    await client.send_message(
        chat_id=message.chat.id,
        text=tr.help_msg(lang=lang)[1],
        reply_markup=InlineKeyboardMarkup(get_buttons(1)),
        reply_to_message_id=message.id,
    )


help_callback_filter = filters.create(lambda _, __, query: query.data.startswith('help+'))


@Client.on_callback_query(help_callback_filter)
async def help_answer(c, callback_query):
    user_id = callback_query.from_user.id
    lang = get_user_lang(user_id)

    # שימוש בצ'אט ID של ההודעה במקום ID של המשתמש
    chat_id = callback_query.message.chat.id
    message_id = callback_query.message.id
    msg = int(callback_query.data.split('+')[1])
    # מענה לקריאת הקולבק להסרת מצב "טוען" בכפתור
    await callback_query.answer()
    # עריכת הודעה עם מקלדת מעודכנת
    await c.edit_message_text(
        chat_id=chat_id,
        message_id=message_id,
        text=tr.help_msg(lang=lang)[msg],
        reply_markup=InlineKeyboardMarkup(get_buttons(msg)),
    )


# שינוי שם הפונקציה כדי למנוע התנגשות עם הפונקציה המובנית map
def get_buttons(pos):
    if pos == 1:
        button = [[InlineKeyboardButton(text='-->', callback_data='help+2')]]
    elif pos == len(tr.help_msg()) - 1:
        if SUPPORT_CHAT_LINK.strip():
            top_row = [
                InlineKeyboardButton(text='Support Chat', url=SUPPORT_CHAT_LINK),
                InlineKeyboardButton(
                    text='Feature Request',
                    url='https://github.com/EliShteinman/telegram_bot/issues/new',
                ),
            ]
        else:
            top_row = [
                InlineKeyboardButton(
                    text='Feature Request',
                    url='https://github.com/EliShteinman/telegram_bot/issues/new',
                )
            ]
        button = [top_row, [InlineKeyboardButton(text='<--', callback_data=f'help+{pos - 1}')]]
    else:
        button = [
            [
                InlineKeyboardButton(text='<--', callback_data=f'help+{pos - 1}'),
                InlineKeyboardButton(text='-->', callback_data=f'help+{pos + 1}'),
            ],
        ]
    return button
