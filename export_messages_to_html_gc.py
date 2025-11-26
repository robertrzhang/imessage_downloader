import sqlite3
import os
import shutil
import html
from datetime import datetime

# SETUP
# 1. Give terminal full disk access in "Privacy & Security"
# 2. Run cp ~/Library/Messages/chat.db ~/Documents/chat.db to make a local copy


# CONFIG
DB_PATH = '/Users/YOUR_USERNAME/Documents/chat.db'
TARGET_NUMBER = 'chat482222574168340509'
EXPORT_FOLDER = 'export'

CONTACTS = {
    '+1123456789': 'Chuck',
    '+1987654321': 'Norris',
}

# CSS Styling
HTML_HEADER = """
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<style>
    body { font-family: -apple-system, Helvetica, Arial, sans-serif; background: #fff; padding: 20px; }
    .container { max_width: 700px; margin: 0 auto; }
    .message-row { display: flex; flex-direction: column; margin-bottom: 15px; }
    
    .bubble { 
        max-width: 70%; 
        padding: 10px 15px; 
        border-radius: 18px; 
        font-size: 14px; 
        line-height: 1.4;
        position: relative;
        word-wrap: break-word;
    }

    .sender-name {
        font-size: 11px;
        color: #888;
        margin-bottom: 2px;
        margin-left: 12px; /* Indent slightly to align with bubble */
    }
    
    /* Sent by ME (Blue) */
    .me-row { align-items: flex-end; }
    .me-bubble { 
        background-color: #007AFF; 
        color: white; 
        border-bottom-right-radius: 4px;
    }
    
    /* Sent by THEM (Gray) */
    .them-row { align-items: flex-start; }
    .them-bubble { 
        background-color: #E5E5EA; 
        color: black; 
        border-bottom-left-radius: 4px;
    }

    .timestamp { font-size: 10px; color: #888; margin-top: 4px; }
    .me-row .timestamp { text-align: right; }
    
    img.attachment { 
        max-width: 100%; 
        border-radius: 10px; 
        margin-top: 5px; 
        display: block;
    }
    
    .error-text { color: red; font-size: 10px; font-style: italic; }
</style>
</head>
<body>
<div class="container">
<h2>Conversation History</h2>
"""

HTML_FOOTER = "</div></body></html>"

def get_messages():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    query = """
    SELECT
        message.date,
        message.is_from_me,
        message.text,
        attachment.filename,
        attachment.transfer_name,
        attachment.ROWID,
        handle.id
    FROM
        message
        JOIN chat_message_join ON message.ROWID = chat_message_join.message_id
        JOIN chat ON chat_message_join.chat_id = chat.ROWID
        
        -- NEW: Link message to the handle table to find who sent it
        LEFT JOIN handle ON message.handle_id = handle.ROWID
        
        LEFT JOIN message_attachment_join ON message.ROWID = message_attachment_join.message_id
        LEFT JOIN attachment ON message_attachment_join.attachment_id = attachment.ROWID
    WHERE
        chat.chat_identifier = ?
    ORDER BY
        message.date ASC;
    """
    
    cursor.execute(query, (TARGET_NUMBER,))
    return cursor.fetchall()

def main():
    if not os.path.exists(EXPORT_FOLDER):
        os.makedirs(EXPORT_FOLDER)
    img_dir = os.path.join(EXPORT_FOLDER, 'images')
    if not os.path.exists(img_dir):
        os.makedirs(img_dir)

    messages = get_messages()
    print(f"Processing {len(messages)} items...")

    with open(os.path.join(EXPORT_FOLDER, 'chat_log.html'), 'w', encoding='utf-8') as f:
        f.write(HTML_HEADER)

        for row in messages:
            raw_date, is_from_me, text, att_path, att_name, att_id, sender_handle = row

            if raw_date:
                ts = (raw_date / 1000000000) + 978307200
                date_str = datetime.fromtimestamp(ts).strftime('%b %d, %Y %I:%M %p')
            else:
                date_str = ""

            row_class = "me-row" if is_from_me else "them-row"
            bubble_class = "me-bubble" if is_from_me else "them-bubble"
            
            # NAME MAPPING
            sender_html = ""
            if not is_from_me:
                if sender_handle in CONTACTS:
                    display_name = CONTACTS[sender_handle]
                elif sender_handle:
                    display_name = sender_handle
                else:
                    display_name = "Unknown"
                
                sender_html = f'<div class="sender-name">{display_name}</div>'

            # Image copying
            img_html = ""
            if att_path:
                full_source = os.path.expanduser(att_path)
                if os.path.exists(full_source):
                    base_name = att_name if att_name else os.path.basename(att_path)
                    fname = f"{att_id}_{base_name}"
                    dest_path = os.path.join(img_dir, fname)
                    
                    try:
                        if not os.path.exists(dest_path):
                            shutil.copy2(full_source, dest_path)
                        
                        if fname.lower().endswith('.heic'):
                             img_html = f'<img src="images/{fname}" class="attachment" title="Open in Safari to view HEIC">'
                        else:
                             img_html = f'<img src="images/{fname}" class="attachment">'
                    except:
                        img_html = '<div class="error-text">[Image Copy Failed]</div>'
                else:
                    img_html = '<div class="error-text">[Image Not Downloaded to Mac]</div>'

            clean_text = html.escape(text) if text else ""
            
            if not clean_text and not img_html:
                continue 

            html_block = f"""
            <div class="message-row {row_class}">
                {sender_html}
                <div class="bubble {bubble_class}">
                    {img_html}
                    {clean_text}
                </div>
                <div class="timestamp">{date_str}</div>
            </div>
            """
            f.write(html_block)

        f.write(HTML_FOOTER)
    
    print(f"Success! Open '{EXPORT_FOLDER}/chat_log.html' in Safari.")

if __name__ == "__main__":
    main()
