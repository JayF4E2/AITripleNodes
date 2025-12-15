
from flask import Flask, request, jsonify, render_template
from agent import app as agent_app, HumanMessage


app = Flask(__name__, template_folder='templates')
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/ask', methods=['POST'])
def ask():
    data = request.get_json()
    user_input = data.get('question', '')
    if not user_input:
        return jsonify({'error': 'No question provided'}), 400

    config = {"configurable": {"thread_id": "web_session_v1"}}
    initial_state = {"messages": [HumanMessage(content=user_input)]}
    for event in agent_app.stream(initial_state, config=config):
        pass
    final_state = agent_app.get_state(config)
    last_message = final_state.values["messages"][-1].content
    return jsonify({'answer': last_message})

if __name__ == '__main__':
    app.run(debug=True)
