
import gradio as gr
from qa_system import answer_question

custom_css = """
.gradio-container {
    max-width: 1400px !important;
    margin: auto !important;
    background: #0b1020 !important;
}

#main-title {
    text-align: center;
    padding: 25px;
}

#sidebar {
    background: #151d32;
    border: 1px solid #293653;
    border-radius: 16px;
    padding: 20px;
}

#chat-area {
    border: 1px solid #293653;
    border-radius: 16px;
    padding: 15px;
}

footer {
    display: none !important;
}
"""


def chat(message, history):

    answer, sources = answer_question(message)

    if sources:
        source_text = "\n".join(
            f"- {source}" for source in sources
        )
        answer += f"\n\n**📚 Source Documents**\n\n{source_text}"

    return answer


with gr.Blocks(
    title="AI Placement Preparation Assistant"
) as demo:

    gr.Markdown(
        """
        # 🎓 AI Placement Preparation Assistant
        ### Your smart learning companion for placement success
        """,
        elem_id="main-title"
    )

    with gr.Row():

        # Sidebar
        with gr.Column(scale=1, min_width=220):

            with gr.Column(elem_id="sidebar"):

                gr.Markdown(
                    """
                    ## 🚀 Placement AI

                    Your personal preparation assistant.

                    ---

                    ### 📌 Project Features

                    - PDF-based learning
                    - AI question answering
                    - Smart document search
                    - Source references

                    ---

                    ### 🛠️ Technologies

                    - Python
                    - LangChain
                    - Google Gemini
                    - ChromaDB
                    - Gradio

                    ---

                    **Ask. Learn. Prepare. Succeed.**
                    """
                )

        # Main Chat Area
        with gr.Column(scale=4):

            with gr.Column(elem_id="chat-area"):

                gr.Markdown(
                    """
                    ## 💬 Ask Your Questions

                    Ask anything covered in your uploaded
                    placement preparation materials.
                    """
                )

                gr.ChatInterface(
                    fn=chat,
                    chatbot=gr.Chatbot(height=500),
                    textbox=gr.Textbox(
                        placeholder="Type your question here...",
                        container=False
                    ),
                    examples=[
                        "What is SQL?",
                        "What are your greatest strengths?",
                        "Explain the STAR method.",
                        "How should I answer tell me about yourself?",
                        "What is your biggest weakness?"
                    ]
                )

    gr.Markdown(
        """
        <center>
        <p>AI Placement Preparation Assistant | Powered by Google Gemini</p>
        </center>
        """
    )


if __name__ == "__main__":
    demo.launch(
        theme=gr.themes.Soft(),
        css=custom_css
    )
