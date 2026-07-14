from langgraph.graph  import StateGraph,START,END
from typing import TypedDict, Annotated
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import ChatMessage, HumanMessage, SystemMessage, BaseMessage
from dotenv import load_dotenv
import os
from langgraph.checkpoint.sqlite import SqliteSaver
import sqlite3
import requests
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.tools import tool
from langgraph.prebuilt import ToolNode ,tools_condition




load_dotenv()
llm=ChatGoogleGenerativeAI(model="gemini-2.5-flash")

# tools
search_tool=DuckDuckGoSearchRun(region="us-en")

@tool
def claculator(first_num: float, second_num:float, operation:str) ->dict:
     """ perform basic operation on two number
     like add, sub, mul ,and dev"""

     try:
          if operation == 'add':
               result= first_num + second_num
          elif operation == 'sub':
               result= first_num - second_num
          elif operation == 'mul':
               result= first_num* second_num
          elif operation == 'div':
               if second_num == 0:
                    return {"error": "division by zero is not allowed"}
               result= first_num/second_num   
          else:
               return {'error':f"Unsupported operation'{operation}'"}  
          return {"first_num":first_num , "second_num":second_num, "operation":operation,"result":result}
     except Exception as e:
          return {"error":str(e)}          
     


tools=[search_tool,claculator]
llm_with_tools=llm.bind_tools(tools)     





from langgraph.graph.message import add_messages

class chatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]



def chat_node(state: chatState) -> chatState:
    
     messages = state['messages']
     response = llm.invoke(messages)
     return {'messages':[response]}


tool_node =ToolNode(tools)    # review

conn=sqlite3.connect('chatbot.db',check_same_thread=False)
# checkpointer
checkpointer=SqliteSaver(conn=conn)

graph=StateGraph(chatState)

graph.add_node('Chat_node' ,chat_node)
graph.add_edge(START,'Chat_node')
graph.add_edge('Chat_node',END)

chatbot=graph.compile(checkpointer=checkpointer)


def retrive_all_threads():
     all_threads=set()
     for checkpoint in checkpointer.list(None):
         all_threads.add(checkpoint.config['configurable']['thread_id'])

     return list(all_threads)
