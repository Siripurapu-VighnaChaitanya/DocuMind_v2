import { useState, useCallback, useRef } from 'react';
import { chatApi } from '../services/api';

export function useChat() {
  const [messages, setMessages] = useState([]);
  const [chatId, setChatId] = useState(null);
  const [chatSessions, setChatSessions] = useState([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [currentSources, setCurrentSources] = useState([]);
  const [error, setError] = useState(null);
  const abortRef = useRef(false);

  const fetchChatSessions = useCallback(async () => {
    try {
      const data = await chatApi.list();
      setChatSessions(data.chats || []);
    } catch (err) {
      console.error('Failed to fetch chats:', err);
    }
  }, []);

  const loadChat = useCallback(async (id) => {
    try {
      const chat = await chatApi.get(id);
      setChatId(chat.id);
      const msgs = (chat.messages || []).map((m) => ({
        ...m,
        sources: m.sources || [],
        isStreaming: false,
      }));
      setMessages(msgs);
      const lastWithSources = [...msgs].reverse().find((m) => m.sources?.length > 0);
      setCurrentSources(lastWithSources ? lastWithSources.sources : []);
      setError(null);
      return chat;
    } catch (err) {
      console.error('Failed to load chat:', err);
      return null;
    }
  }, []);

  const sendMessage = useCallback(
    async (content, documentIds) => {
      if (!content.trim() || isStreaming) return;

      setError(null);
      abortRef.current = false;

      const userMessage = {
        id: `temp-${Date.now()}`,
        role: 'user',
        content: content.trim(),
        sources: [],
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, userMessage]);

      const assistantMessage = {
        id: `temp-assistant-${Date.now()}`,
        role: 'assistant',
        content: '',
        sources: [],
        created_at: new Date().toISOString(),
        isStreaming: true,
      };
      setMessages((prev) => [...prev, assistantMessage]);
      setIsStreaming(true);

      try {
        const newChatId = await chatApi.sendMessage(
          {
            message: content.trim(),
            chat_id: chatId || undefined,
            document_ids: documentIds,
          },
          (event) => {
            if (abortRef.current) return;

            switch (event.type) {
              case 'sources':
                setCurrentSources(event.sources);
                setMessages((prev) => {
                  const updated = [...prev];
                  const last = updated[updated.length - 1];
                  if (last?.role === 'assistant') {
                    updated[updated.length - 1] = {
                      ...last,
                      sources: event.sources,
                    };
                  }
                  return updated;
                });
                break;

              case 'token':
                setMessages((prev) => {
                  const updated = [...prev];
                  const last = updated[updated.length - 1];
                  if (last?.role === 'assistant') {
                    updated[updated.length - 1] = {
                      ...last,
                      content: last.content + event.content,
                    };
                  }
                  return updated;
                });
                break;

              case 'done':
                setMessages((prev) => {
                  const updated = [...prev];
                  const last = updated[updated.length - 1];
                  if (last?.role === 'assistant') {
                    updated[updated.length - 1] = {
                      ...last,
                      id: event.message_id,
                      isStreaming: false,
                    };
                  }
                  return updated;
                });
                setIsStreaming(false);
                break;

              case 'error':
                setError(event.message);
                setIsStreaming(false);
                setMessages((prev) => prev.filter((m) => !m.isStreaming));
                break;
            }
          }
        );

        if (!chatId && newChatId) {
          setChatId(newChatId);
        }

        fetchChatSessions();
      } catch (err) {
        setError(err.message || 'Failed to send message');
        setIsStreaming(false);
        setMessages((prev) => prev.filter((m) => !m.isStreaming));
      }
    },
    [chatId, isStreaming, fetchChatSessions]
  );

  const newChat = useCallback(() => {
    setChatId(null);
    setMessages([]);
    setCurrentSources([]);
    setError(null);
  }, []);

  const deleteChat = useCallback(
    async (id) => {
      try {
        await chatApi.delete(id);
        setChatSessions((prev) => prev.filter((c) => c.id !== id));
        if (chatId === id) {
          newChat();
        }
      } catch (err) {
        console.error('Failed to delete chat:', err);
      }
    },
    [chatId, newChat]
  );

  return {
    messages,
    chatId,
    chatSessions,
    isStreaming,
    currentSources,
    error,
    sendMessage,
    loadChat,
    newChat,
    deleteChat,
    fetchChatSessions,
  };
}
