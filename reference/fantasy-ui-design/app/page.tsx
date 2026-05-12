"use client"

import { useState } from "react"
import { Home, Bell, Mail, Settings, Crown } from "lucide-react"
import Image from "next/image"
import { useRouter } from "next/navigation"

interface ClickableArea {
  id: string
  name: string
  top: string
  left: string
  width: string
  height: string
}

const clickableAreas: ClickableArea[] = [
  { id: "knowledge-castle", name: "我的知识城堡", top: "22%", left: "5%", width: "35%", height: "45%" },
  { id: "knowledge-square", name: "知识广场", top: "38%", left: "35%", width: "25%", height: "30%" },
  { id: "friend-castle", name: "好友城堡", top: "18%", left: "62%", width: "30%", height: "35%" },
  { id: "circle-garden", name: "圈子花园", top: "55%", left: "60%", width: "35%", height: "30%" },
]

const navItems = [
  { id: "home", icon: Home, label: "首页", active: true },
  { id: "backpack", icon: BackpackIcon, label: "背包" },
  { id: "tasks", icon: TasksIcon, label: "任务" },
  { id: "friends", icon: FriendsIcon, label: "好友" },
  { id: "profile", icon: Crown, label: "我的" },
]

function BackpackIcon({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="currentColor" className={className}>
      <path d="M7 5V2a1 1 0 011-1h8a1 1 0 011 1v3h3a2 2 0 012 2v14a2 2 0 01-2 2H4a2 2 0 01-2-2V7a2 2 0 012-2h3zm2-2v2h6V3H9zm-5 6v12h16V9H4zm6 2h4v2h-4v-2z" />
    </svg>
  )
}

function TasksIcon({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="currentColor" className={className}>
      <path d="M19 3H5c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2zm-7 14H6v-2h6v2zm4-4H6v-2h10v2zm0-4H6V7h10v2z" />
    </svg>
  )
}

function FriendsIcon({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="currentColor" className={className}>
      <path d="M16 11c1.66 0 2.99-1.34 2.99-3S17.66 5 16 5c-1.66 0-3 1.34-3 3s1.34 3 3 3zm-8 0c1.66 0 2.99-1.34 2.99-3S9.66 5 8 5C6.34 5 5 6.34 5 8s1.34 3 3 3zm0 2c-2.33 0-7 1.17-7 3.5V19h14v-2.5c0-2.33-4.67-3.5-7-3.5zm8 0c-.29 0-.62.02-.97.05 1.16.84 1.97 1.97 1.97 3.45V19h6v-2.5c0-2.33-4.67-3.5-7-3.5z" />
    </svg>
  )
}

export default function BardWorld() {
  const router = useRouter()
  const [activeNav, setActiveNav] = useState("home")
  const [hoveredArea, setHoveredArea] = useState<string | null>(null)
  const [clickedArea, setClickedArea] = useState<string | null>(null)

  const handleAreaClick = (area: ClickableArea) => {
    setClickedArea(area.id)
    
    // Navigate to chat page when clicking on Knowledge Castle
    if (area.id === "knowledge-castle") {
      setTimeout(() => {
        router.push("/chat")
      }, 300)
      return
    }
    
    // You can add navigation or modal logic here for other areas
    setTimeout(() => setClickedArea(null), 300)
  }

  return (
    <div className="min-h-screen bg-[#f5e6d3] flex flex-col">
      {/* Header */}
      <header className="flex items-center justify-between px-4 py-3 bg-gradient-to-b from-[#f8f0e3] to-[#f5e6d3]">
        {/* User Profile */}
        <div className="flex items-center gap-2">
          <div className="w-12 h-12 rounded-full border-4 border-[#8b7355] bg-[#d4c4a8] overflow-hidden flex items-center justify-center shadow-md">
            <span className="text-2xl">🐻</span>
          </div>
          <span className="text-[#5c4a32] font-medium text-sm hidden sm:block">诗意的旅人</span>
        </div>

        {/* Title */}
        <div className="bg-[#f8f0e3] px-6 py-2 rounded-full border-2 border-[#d4c4a8] shadow-inner">
          <h1 className="text-[#6b5344] font-bold text-lg sm:text-xl tracking-wider">吟游诗人</h1>
        </div>

        {/* Action Icons */}
        <div className="flex items-center gap-2">
          <button 
            className="w-10 h-10 rounded-xl bg-[#c9b896] flex items-center justify-center hover:bg-[#b8a785] transition-colors shadow-md active:scale-95"
            onClick={() => router.push("/chat")}
          >
            <Bell className="w-5 h-5 text-[#5c4a32]" />
          </button>
          <button 
            className="w-10 h-10 rounded-xl bg-[#c9b896] flex items-center justify-center hover:bg-[#b8a785] transition-colors shadow-md active:scale-95"
          >
            <Mail className="w-5 h-5 text-[#5c4a32]" />
          </button>
          <button 
            className="w-10 h-10 rounded-xl bg-[#c9b896] flex items-center justify-center hover:bg-[#b8a785] transition-colors shadow-md active:scale-95"
            onClick={() => router.push("/login")}
          >
            <Settings className="w-5 h-5 text-[#5c4a32]" />
          </button>
        </div>
      </header>

      {/* Main Game Area */}
      <main className="flex-1 relative overflow-hidden">
        {/* Background Image */}
        <div className="absolute inset-0">
          <Image
            src="https://hebbkx1anhila5yf.public.blob.vercel-storage.com/image-xvncqDJLcVEMGIkZ2QrXZ1nCoMv4Q1.png"
            alt="吟游诗人世界"
            fill
            className="object-cover object-top"
            priority
          />
        </div>

        {/* Clickable Areas Overlay */}
        <div className="absolute inset-0">
          {clickableAreas.map((area) => (
            <button
              key={area.id}
              className={`absolute cursor-pointer transition-all duration-200 rounded-2xl ${
                hoveredArea === area.id 
                  ? "bg-white/20 ring-4 ring-[#f8d49e]/60 shadow-lg" 
                  : "bg-transparent hover:bg-white/10"
              } ${clickedArea === area.id ? "scale-95" : ""}`}
              style={{
                top: area.top,
                left: area.left,
                width: area.width,
                height: area.height,
              }}
              onMouseEnter={() => setHoveredArea(area.id)}
              onMouseLeave={() => setHoveredArea(null)}
              onClick={() => handleAreaClick(area)}
              aria-label={area.name}
            >
              {hoveredArea === area.id && (
                <div className="absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 bg-[#f8f0e3]/95 px-4 py-2 rounded-xl border-2 border-[#d4c4a8] shadow-lg">
                  <span className="text-[#5c4a32] font-bold text-sm whitespace-nowrap">{area.name}</span>
                </div>
              )}
            </button>
          ))}
        </div>

        {/* Floating Labels (visible by default) */}
        <div className="absolute inset-0 pointer-events-none">
          <div className="absolute top-[25%] left-[12%] bg-[#f8f0e3]/95 px-3 py-1.5 rounded-lg border-2 border-[#d4c4a8] shadow-md">
            <span className="text-[#5c4a32] font-bold text-xs sm:text-sm">我的知识城堡</span>
          </div>
          <div className="absolute top-[35%] left-[42%] bg-[#f8f0e3]/95 px-3 py-1.5 rounded-lg border-2 border-[#d4c4a8] shadow-md">
            <span className="text-[#5c4a32] font-bold text-xs sm:text-sm">知识广场</span>
          </div>
          <div className="absolute top-[20%] right-[12%] bg-[#f8f0e3]/95 px-3 py-1.5 rounded-lg border-2 border-[#d4c4a8] shadow-md">
            <span className="text-[#5c4a32] font-bold text-xs sm:text-sm">好友城堡</span>
          </div>
          <div className="absolute top-[58%] right-[12%] bg-[#f8f0e3]/95 px-3 py-1.5 rounded-lg border-2 border-[#d4c4a8] shadow-md">
            <span className="text-[#5c4a32] font-bold text-xs sm:text-sm">圈子花园</span>
          </div>
        </div>
      </main>

      {/* Bottom Navigation */}
      <nav className="bg-[#f8f0e3] border-t-2 border-[#d4c4a8] px-4 py-2 safe-area-pb">
        <div className="flex items-center justify-around max-w-md mx-auto">
          {navItems.map((item) => {
            const Icon = item.icon
            const isActive = activeNav === item.id
            return (
              <button
                key={item.id}
                className={`flex flex-col items-center gap-1 py-2 px-4 rounded-2xl transition-all duration-200 ${
                  isActive 
                    ? "bg-[#a8e6cf]/60 shadow-md scale-105" 
                    : "hover:bg-[#d4c4a8]/40 active:scale-95"
                }`}
                onClick={() => setActiveNav(item.id)}
              >
                <div className={`w-8 h-8 flex items-center justify-center ${
                  isActive ? "text-[#3a7d5c]" : "text-[#8b7355]"
                }`}>
                  <Icon className="w-6 h-6" />
                </div>
                <span className={`text-xs font-medium ${
                  isActive ? "text-[#3a7d5c]" : "text-[#8b7355]"
                }`}>
                  {item.label}
                </span>
              </button>
            )
          })}
        </div>
      </nav>

      {/* Click Feedback Toast */}
      {clickedArea && (
        <div className="fixed top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 bg-[#5c4a32]/90 text-white px-6 py-3 rounded-xl shadow-2xl z-50 animate-in fade-in zoom-in duration-200">
          <span className="font-medium">
            进入 {clickableAreas.find(a => a.id === clickedArea)?.name}
          </span>
        </div>
      )}
    </div>
  )
}
