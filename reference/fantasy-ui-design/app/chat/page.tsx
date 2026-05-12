"use client"

import { useState, useRef, useEffect } from "react"
import { ArrowLeft, Bell, Settings, Camera, FileText, Send } from "lucide-react"
import Image from "next/image"
import Link from "next/link"

interface Message {
  id: string
  content: string
  sender: "user" | "bard"
  timestamp: Date
}

const initialMessages: Message[] = [
  {
    id: "1",
    content: "你好呀，今天想和我聊聊哪本书？",
    sender: "bard",
    timestamp: new Date(),
  },
  {
    id: "2",
    content: "我刚读了一本关于中世纪诗歌的书",
    sender: "user",
    timestamp: new Date(),
  },
]

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>(initialMessages)
  const [inputValue, setInputValue] = useState("")
  const messagesEndRef = useRef<HTMLDivElement>(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const handleSend = () => {
    if (!inputValue.trim()) return

    const userMessage: Message = {
      id: Date.now().toString(),
      content: inputValue,
      sender: "user",
      timestamp: new Date(),
    }

    setMessages((prev) => [...prev, userMessage])
    setInputValue("")

    // Simulate bard response
    setTimeout(() => {
      const bardResponses = [
        "中世纪诗歌真是太美妙了！那个时代的吟游诗人用诗歌记录着历史与爱情。",
        "你读的是哪位诗人的作品呢？我对但丁和彼特拉克的作品特别感兴趣。",
        "诗歌是心灵的窗户，让我们一起探索文字的奥秘吧！",
      ]
      const randomResponse = bardResponses[Math.floor(Math.random() * bardResponses.length)]

      const bardMessage: Message = {
        id: (Date.now() + 1).toString(),
        content: randomResponse,
        sender: "bard",
        timestamp: new Date(),
      }
      setMessages((prev) => [...prev, bardMessage])
    }, 1000)
  }

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <div className="min-h-screen bg-[#f5e6d3] flex flex-col">
      {/* Header */}
      <header className="flex items-center justify-between px-4 py-3 bg-gradient-to-b from-[#f8f0e3] to-[#f5e6d3] border-b border-[#d4c4a8]">
        {/* Back Button & Title */}
        <div className="flex items-center gap-3">
          <Link
            href="/"
            className="w-10 h-10 rounded-full bg-[#f8f0e3] flex items-center justify-center hover:bg-[#e8dcc8] transition-colors shadow-md active:scale-95"
          >
            <ArrowLeft className="w-5 h-5 text-[#5c4a32]" />
          </Link>
          <span className="text-[#5c4a32] font-medium">与吟游诗人对话</span>
        </div>

        {/* Logo */}
        <div className="bg-[#f8f0e3] px-5 py-1.5 rounded-full border-2 border-[#d4c4a8] shadow-inner">
          <h1 className="text-[#6b5344] font-bold text-lg tracking-wider">吟游诗人</h1>
        </div>

        {/* Action Icons */}
        <div className="flex items-center gap-2">
          <button className="w-10 h-10 rounded-xl bg-[#c9b896] flex items-center justify-center hover:bg-[#b8a785] transition-colors shadow-md active:scale-95">
            <Bell className="w-5 h-5 text-[#5c4a32]" />
          </button>
          <button className="w-10 h-10 rounded-xl bg-[#c9b896] flex items-center justify-center hover:bg-[#b8a785] transition-colors shadow-md active:scale-95">
            <Settings className="w-5 h-5 text-[#5c4a32]" />
          </button>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 flex overflow-hidden">
        {/* Left Side - Character */}
        <div className="hidden lg:block w-1/2 relative">
          <Image
            src="https://hebbkx1anhila5yf.public.blob.vercel-storage.com/image-itsnWS8JT8jeXy93si3b5pC9TeAfze.png"
            alt="吟游诗人角色"
            fill
            className="object-cover object-left"
            priority
          />
          {/* Overlay to hide the chat panel from original image */}
          <div className="absolute inset-0 bg-gradient-to-r from-transparent via-transparent to-[#f5e6d3]" />
        </div>

        {/* Right Side - Chat Panel */}
        <div className="flex-1 lg:w-1/2 flex flex-col bg-[#faf6f0] lg:rounded-l-3xl shadow-2xl overflow-hidden">
          {/* Chat Messages */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {messages.map((message) => (
              <div
                key={message.id}
                className={`flex items-start gap-3 ${
                  message.sender === "user" ? "flex-row-reverse" : ""
                }`}
              >
                {/* Avatar */}
                <div
                  className={`w-10 h-10 rounded-full flex-shrink-0 overflow-hidden border-2 ${
                    message.sender === "bard"
                      ? "border-[#d4c4a8] bg-[#f8f0e3]"
                      : "border-[#a8d5ba] bg-[#e8f5ee]"
                  }`}
                >
                  {message.sender === "bard" ? (
                    <div className="w-full h-full flex items-center justify-center text-lg">
                      🐕
                    </div>
                  ) : (
                    <div className="w-full h-full flex items-center justify-center text-lg">
                      👤
                    </div>
                  )}
                </div>

                {/* Message Bubble */}
                <div className={`flex flex-col max-w-[70%] ${message.sender === "user" ? "items-end" : ""}`}>
                  {message.sender === "bard" && (
                    <span className="text-xs text-[#8b7355] mb-1 ml-1">吟游诗人</span>
                  )}
                  <div
                    className={`px-4 py-3 rounded-2xl ${
                      message.sender === "bard"
                        ? "bg-[#ebe5dc] text-[#5c4a32] rounded-tl-md"
                        : "bg-[#7eb8a0] text-white rounded-tr-md"
                    }`}
                  >
                    <p className="text-sm leading-relaxed">{message.content}</p>
                  </div>
                </div>
              </div>
            ))}
            <div ref={messagesEndRef} />
          </div>

          {/* Input Area */}
          <div className="p-4 bg-[#f8f0e3] border-t border-[#e0d5c5]">
            <div className="flex items-center gap-3">
              {/* Text Input */}
              <div className="flex-1 bg-white rounded-2xl border-2 border-[#e0d5c5] px-4 py-3 flex items-center">
                <input
                  type="text"
                  placeholder="输入你的问题或分享..."
                  value={inputValue}
                  onChange={(e) => setInputValue(e.target.value)}
                  onKeyDown={handleKeyPress}
                  className="flex-1 bg-transparent outline-none text-[#5c4a32] placeholder:text-[#b8a78a] text-sm"
                />
              </div>

              {/* Action Buttons */}
              <button className="w-11 h-11 rounded-xl bg-[#e8dcc8] flex items-center justify-center hover:bg-[#d8ccb8] transition-colors active:scale-95">
                <Camera className="w-5 h-5 text-[#8b7355]" />
              </button>
              <button className="w-11 h-11 rounded-xl bg-[#e8dcc8] flex items-center justify-center hover:bg-[#d8ccb8] transition-colors active:scale-95">
                <FileText className="w-5 h-5 text-[#8b7355]" />
              </button>

              {/* Send Button */}
              <button
                onClick={handleSend}
                disabled={!inputValue.trim()}
                className="px-5 py-3 rounded-xl bg-[#7eb8a0] text-white font-medium hover:bg-[#6da88f] transition-colors active:scale-95 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                发送
              </button>
            </div>
          </div>
        </div>
      </main>
    </div>
  )
}
