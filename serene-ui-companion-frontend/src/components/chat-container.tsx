
import { useRef, useEffect, useState } from "react";
import { ChatMessage } from "@/components/chat-message";
import { ChatInput } from "@/components/chat-input";
import { useToast } from "@/hooks/use-toast";

type Message = {
  id: number;
  content: string;
  role: "user" | "assistant";
};

const INITIAL_GREETING = "Hi there, I'm Serene, your mental health assistant. How are you feeling today?";

export function ChatContainer() {
  const [messages, setMessages] = useState<Message[]>([
    { 
      id: 1, 
      role: "assistant", 
      content: INITIAL_GREETING
    }
  ]);
  const [isLoading, setIsLoading] = useState(false);
  const scrollAreaRef = useRef<HTMLDivElement>(null);
  const { toast } = useToast();

  // Call the API and get assistant response
  const fetchAssistantResponse = async (userText: string) => {
    try {
      const response = await fetch("http://127.0.0.1:8000/predict", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ text: userText }),
      });

      if (!response.ok) {
        throw new Error(`API request failed with status ${response.status}`);
      }

      const data = await response.json();
      return typeof data.response === "string"
        ? data.response
        : "Sorry, I couldn't understand your message.";
    } catch (error) {
      toast({
        title: "Error",
        description: "Failed to fetch assistant response. Please try again.",
        variant: "destructive",
      });
      return "Sorry, I'm having trouble connecting to my knowledge. Please try again later.";
    }
  };

  const handleSendMessage = async (content: string) => {
    // Add user message
    const userMessage = {
      id: messages.length + 1,
      content,
      role: "user" as const
    };
    
    setMessages((prev) => [...prev, userMessage]);
    setIsLoading(true);

    // Call API and add assistant message
    const botReply = await fetchAssistantResponse(content);

    const botMessage = {
      id: messages.length + 2,
      content: botReply,
      role: "assistant" as const
    };
    
    setMessages((prev) => [...prev, botMessage]);
    setIsLoading(false);
  };

  // Always scroll to bottom on new message
  useEffect(() => {
    if (scrollAreaRef.current) {
      scrollAreaRef.current.scrollTop = scrollAreaRef.current.scrollHeight;
    }
  }, [messages, isLoading]);

  return (
    <div className="relative flex-1 flex flex-col min-h-0 items-center">
      {/* Message area */}
      <div
        ref={scrollAreaRef}
        className="flex-1 w-full max-w-3xl overflow-y-auto px-2 md:px-0 pb-4 md:pb-6 bg-background/70 backdrop-blur-lg"
        style={{ minHeight: 0 }}
      >
        <div className="flex flex-col gap-4 pt-2 md:pt-4 w-full">
          {messages.map((message) => (
            <ChatMessage
              key={message.id}
              content={message.content}
              role={message.role}
            />
          ))}
          {isLoading && (
            <ChatMessage
              content="Thinking..."
              role="assistant"
              isLoading={true}
            />
          )}
        </div>
      </div>
      {/* Input fixed to the bottom */}
      <div className="sticky bottom-0 left-0 w-full max-w-3xl bg-background/95 backdrop-blur-xl z-10 border-t border-border">
        <ChatInput onSend={handleSendMessage} isLoading={isLoading} />
      </div>
    </div>
  );
}
