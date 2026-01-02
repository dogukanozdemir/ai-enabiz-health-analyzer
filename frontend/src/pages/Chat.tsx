import React, { useState, useEffect, useRef } from 'react';
import { useUser } from '../context/UserContext';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

interface ChatMessage {
  id?: number;
  role: 'user' | 'assistant';
  message: string;
  timestamp?: string;
}

const Chat: React.FC = () => {
  const { selectedUser } = useUser();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const suggestedQuestions = [
    "Explain my latest blood test results",
    "What do my recent imaging reports show?",
    "Are there any concerning trends in my health data?",
    "What should I monitor based on my test history?"
  ];

  useEffect(() => {
    if (selectedUser) {
      loadChatHistory();
    }
  }, [selectedUser]);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const loadChatHistory = async () => {
    if (!selectedUser) return;

    try {
      const response = await fetch(`http://localhost:8000/api/chat/history/${selectedUser.id}`);
      if (response.ok) {
        const history = await response.json();
        setMessages(history);
      }
    } catch (error) {
      console.error('Failed to load chat history:', error);
    }
  };

  const sendMessage = async (messageText: string) => {
    if (!messageText.trim() || !selectedUser || isLoading) return;

    const userMessage: ChatMessage = {
      role: 'user',
      message: messageText,
      timestamp: new Date().toISOString()
    };

    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);

    try {
      const response = await fetch('http://localhost:8000/api/chat/message', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: selectedUser.id,
          message: messageText
        })
      });

      if (response.ok) {
        const data = await response.json();
        const assistantMessage: ChatMessage = {
          role: 'assistant',
          message: data.response,
          timestamp: new Date().toISOString()
        };
        setMessages(prev => [...prev, assistantMessage]);
      } else {
        const error = await response.json();
        alert(`Failed to get response: ${error.detail}`);
      }
    } catch (error) {
      console.error('Chat error:', error);
      alert('Failed to send message');
    } finally {
      setIsLoading(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    sendMessage(input);
  };

  if (!selectedUser) {
    return (
      <div style={{ padding: '20px' }}>
        <h1>Health Chatbot</h1>
        <div style={{
          padding: '20px',
          backgroundColor: '#fff3cd',
          border: '1px solid #ffc107',
          borderRadius: '4px'
        }}>
          Please select a user profile to start chatting.
        </div>
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: 'calc(100vh - 100px)', padding: '20px' }}>
      <h1 style={{ marginBottom: '20px' }}>Health Chatbot - {selectedUser.name}</h1>
      
      {/* Suggested Questions */}
      {messages.length === 0 && (
        <div style={{ marginBottom: '20px' }}>
          <h3 style={{ marginBottom: '10px' }}>Suggested Questions:</h3>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '10px' }}>
            {suggestedQuestions.map((question, idx) => (
              <button
                key={idx}
                onClick={() => sendMessage(question)}
                disabled={isLoading}
                style={{
                  padding: '8px 16px',
                  border: '1px solid #007bff',
                  borderRadius: '20px',
                  backgroundColor: 'white',
                  color: '#007bff',
                  cursor: isLoading ? 'not-allowed' : 'pointer',
                  fontSize: '14px'
                }}
              >
                {question}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Messages */}
      <div style={{
        flex: 1,
        overflowY: 'auto',
        border: '1px solid #ddd',
        borderRadius: '8px',
        padding: '20px',
        marginBottom: '20px',
        backgroundColor: '#f9f9f9'
      }}>
        {messages.map((msg, idx) => (
          <div
            key={idx}
            style={{
              display: 'flex',
              justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start',
              marginBottom: '15px'
            }}
          >
            <div style={{
              maxWidth: '70%',
              padding: '12px 16px',
              borderRadius: '12px',
              backgroundColor: msg.role === 'user' ? '#007bff' : 'white',
              color: msg.role === 'user' ? 'white' : 'black',
              border: msg.role === 'assistant' ? '1px solid #ddd' : 'none',
              wordWrap: 'break-word'
            }}>
              <div style={{ 
                fontSize: '12px', 
                marginBottom: '5px', 
                opacity: 0.8,
                fontWeight: 'bold'
              }}>
                {msg.role === 'user' ? 'You' : 'AI Assistant'}
              </div>
              <div style={{ fontSize: '14px', lineHeight: '1.6' }}>
                {msg.role === 'assistant' ? (
                  <ReactMarkdown 
                    remarkPlugins={[remarkGfm]}
                    components={{
                      p: ({node, ...props}) => <p style={{margin: '0.5rem 0'}} {...props} />,
                      ul: ({node, ...props}) => <ul style={{marginLeft: '1.2rem', margin: '0.5rem 0'}} {...props} />,
                      ol: ({node, ...props}) => <ol style={{marginLeft: '1.2rem', margin: '0.5rem 0'}} {...props} />,
                      li: ({node, ...props}) => <li style={{marginBottom: '0.25rem'}} {...props} />,
                      strong: ({node, ...props}) => <strong style={{fontWeight: 600}} {...props} />,
                    }}
                  >
                    {msg.message}
                  </ReactMarkdown>
                ) : (
                  msg.message
                )}
              </div>
            </div>
          </div>
        ))}
        {isLoading && (
          <div style={{ display: 'flex', justifyContent: 'flex-start', marginBottom: '15px' }}>
            <div style={{
              padding: '12px 16px',
              borderRadius: '12px',
              backgroundColor: 'white',
              border: '1px solid #ddd'
            }}>
              <div style={{ fontSize: '14px' }}>Thinking...</div>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <form onSubmit={handleSubmit} style={{ display: 'flex', gap: '10px' }}>
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about your health data..."
          disabled={isLoading}
          style={{
            flex: 1,
            padding: '12px',
            border: '2px solid #ddd',
            borderRadius: '8px',
            fontSize: '16px'
          }}
        />
        <button
          type="submit"
          disabled={!input.trim() || isLoading}
          style={{
            padding: '12px 24px',
            border: 'none',
            borderRadius: '8px',
            backgroundColor: input.trim() && !isLoading ? '#007bff' : '#ccc',
            color: 'white',
            cursor: input.trim() && !isLoading ? 'pointer' : 'not-allowed',
            fontSize: '16px',
            fontWeight: 'bold'
          }}
        >
          Send
        </button>
      </form>
    </div>
  );
};

export default Chat;

