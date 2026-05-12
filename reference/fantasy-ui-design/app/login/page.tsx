"use client"

import { useState } from "react"
import { User, Lock, Users, BookOpen, UserCircle, Settings } from "lucide-react"
import { useRouter } from "next/navigation"

export default function LoginPage() {
  const router = useRouter()
  const [username, setUsername] = useState("")
  const [password, setPassword] = useState("")
  const [rememberMe, setRememberMe] = useState(false)

  const handleLogin = (e: React.FormEvent) => {
    e.preventDefault()
    // Navigate to home page after login
    router.push("/")
  }

  const bottomNav = [
    { id: "community", label: "社区广场", icon: Users },
    { id: "knowledge", label: "知识圈子", icon: BookOpen },
    { id: "profile", label: "个人空间", icon: UserCircle },
    { id: "settings", label: "设置与隐私", icon: Settings },
  ]

  return (
    <div className="min-h-screen bg-[#f5e6d3] flex flex-col relative overflow-hidden">
      {/* Decorative vine borders */}
      <div className="absolute top-0 left-0 w-16 h-full opacity-40 pointer-events-none">
        <svg viewBox="0 0 60 800" className="w-full h-full" preserveAspectRatio="xMidYMid slice">
          <path
            d="M30 0 Q20 100 30 200 Q40 300 30 400 Q20 500 30 600 Q40 700 30 800"
            stroke="#6b8e5e"
            strokeWidth="2"
            fill="none"
          />
          {[50, 150, 250, 350, 450, 550, 650, 750].map((y, i) => (
            <g key={i}>
              <ellipse cx={i % 2 === 0 ? 20 : 40} cy={y} rx="8" ry="5" fill="#7a9e6a" opacity="0.7" />
              <ellipse cx={i % 2 === 0 ? 25 : 35} cy={y + 10} rx="6" ry="4" fill="#8aae7a" opacity="0.6" />
            </g>
          ))}
        </svg>
      </div>
      <div className="absolute top-0 right-0 w-16 h-full opacity-40 pointer-events-none">
        <svg viewBox="0 0 60 800" className="w-full h-full" preserveAspectRatio="xMidYMid slice">
          <path
            d="M30 0 Q40 100 30 200 Q20 300 30 400 Q40 500 30 600 Q20 700 30 800"
            stroke="#6b8e5e"
            strokeWidth="2"
            fill="none"
          />
          {[50, 150, 250, 350, 450, 550, 650, 750].map((y, i) => (
            <g key={i}>
              <ellipse cx={i % 2 === 0 ? 40 : 20} cy={y} rx="8" ry="5" fill="#7a9e6a" opacity="0.7" />
              <ellipse cx={i % 2 === 0 ? 35 : 25} cy={y + 10} rx="6" ry="4" fill="#8aae7a" opacity="0.6" />
            </g>
          ))}
        </svg>
      </div>

      {/* Floating musical notes */}
      <div className="absolute inset-0 pointer-events-none overflow-hidden">
        {[...Array(8)].map((_, i) => (
          <div
            key={i}
            className="absolute text-[#8b7355] opacity-30 animate-pulse"
            style={{
              left: `${10 + Math.random() * 80}%`,
              top: `${10 + Math.random() * 40}%`,
              fontSize: `${12 + Math.random() * 8}px`,
              animationDelay: `${i * 0.5}s`,
            }}
          >
            ♪
          </div>
        ))}
      </div>

      {/* Main content */}
      <div className="flex-1 flex flex-col items-center justify-center px-6 py-8 relative z-10">
        {/* Title */}
        <div className="mb-6">
          <h1 className="text-5xl font-bold text-[#6b5a3e] tracking-wider" style={{
            textShadow: "2px 2px 0 #f5e6d3, 3px 3px 0 #d4c4a8",
            fontFamily: "serif"
          }}>
            吟游诗人
          </h1>
          <div className="flex justify-center mt-2">
            <svg width="80" height="20" viewBox="0 0 80 20">
              <path d="M0 10 Q20 0 40 10 Q60 20 80 10" stroke="#7a9e6a" strokeWidth="2" fill="none" />
              <ellipse cx="40" cy="15" rx="6" ry="4" fill="#7a9e6a" opacity="0.6" />
            </svg>
          </div>
        </div>

        {/* Poetic quotes */}
        <div className="w-full max-w-md flex justify-between mb-4 px-2">
          <div className="text-xs text-[#8b7355] opacity-70 text-left leading-relaxed">
            知识是<br />照亮心灵的<br />微光。
          </div>
          <div className="text-xs text-[#8b7355] opacity-70 text-right leading-relaxed">
            今日诗句<br />山高水远<br />书页间<br />皆是风景。
          </div>
        </div>

        {/* Character placeholder area */}
        <div className="w-32 h-32 mb-6 relative">
          <div className="absolute inset-0 bg-gradient-to-b from-[#e8dcc8] to-[#d4c4a8] rounded-full opacity-50" />
          <div className="absolute inset-4 flex items-center justify-center">
            <div className="text-6xl">🐕</div>
          </div>
        </div>

        {/* Login form */}
        <form onSubmit={handleLogin} className="w-full max-w-sm space-y-4">
          {/* Username field */}
          <div className="relative">
            <div className="absolute left-4 top-1/2 -translate-y-1/2 text-[#a09080]">
              <User className="w-5 h-5" />
            </div>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="请输入账号/邮箱/手机号"
              className="w-full pl-12 pr-4 py-4 bg-[#f0e8dc]/80 backdrop-blur-sm rounded-full border-2 border-[#d4c4a8] text-[#5c4a32] placeholder-[#a09080] focus:outline-none focus:border-[#b8a785] transition-colors"
            />
          </div>

          {/* Password field */}
          <div className="relative">
            <div className="absolute left-4 top-1/2 -translate-y-1/2 text-[#a09080]">
              <Lock className="w-5 h-5" />
            </div>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="请输入密码"
              className="w-full pl-12 pr-4 py-4 bg-[#f0e8dc]/80 backdrop-blur-sm rounded-full border-2 border-[#d4c4a8] text-[#5c4a32] placeholder-[#a09080] focus:outline-none focus:border-[#b8a785] transition-colors"
            />
          </div>

          {/* Forgot password & Remember me */}
          <div className="flex justify-between items-center px-2">
            <button type="button" className="text-sm text-[#8b7355] hover:text-[#6b5a3e] transition-colors">
              忘记密码?
            </button>
            <label className="flex items-center gap-2 cursor-pointer">
              <span className="text-sm text-[#8b7355]">记住我</span>
              <div
                className={`w-5 h-5 rounded border-2 flex items-center justify-center transition-colors ${
                  rememberMe ? "bg-[#7a9e6a] border-[#7a9e6a]" : "border-[#d4c4a8] bg-[#f0e8dc]"
                }`}
                onClick={() => setRememberMe(!rememberMe)}
              >
                {rememberMe && (
                  <svg className="w-3 h-3 text-white" viewBox="0 0 12 12" fill="none">
                    <path d="M2 6L5 9L10 3" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                )}
              </div>
            </label>
          </div>

          {/* Login button */}
          <button
            type="submit"
            className="w-full py-4 bg-gradient-to-b from-[#d4b896] to-[#c4a880] rounded-full text-[#5c4a32] font-bold text-xl shadow-lg hover:from-[#c4a880] hover:to-[#b49870] active:scale-[0.98] transition-all border-2 border-[#b49870]"
            style={{
              boxShadow: "0 4px 0 #a08868, 0 6px 10px rgba(0,0,0,0.15)",
            }}
          >
            <span className="flex items-center justify-center gap-2">
              <svg width="16" height="16" viewBox="0 0 16 16" className="opacity-60">
                <path d="M2 8 Q5 4 8 8 Q11 12 14 8" stroke="#7a9e6a" strokeWidth="1.5" fill="none" />
              </svg>
              登录
              <svg width="16" height="16" viewBox="0 0 16 16" className="opacity-60">
                <path d="M2 8 Q5 12 8 8 Q11 4 14 8" stroke="#7a9e6a" strokeWidth="1.5" fill="none" />
              </svg>
            </span>
          </button>
        </form>

        {/* Other login methods */}
        <div className="mt-6 text-center">
          <div className="flex items-center gap-3 justify-center mb-4">
            <div className="h-px w-12 bg-[#d4c4a8]" />
            <span className="text-sm text-[#a09080]">其他登录方式</span>
            <div className="h-px w-12 bg-[#d4c4a8]" />
          </div>
          <div className="flex justify-center gap-4">
            {/* QQ */}
            <button className="w-12 h-12 rounded-full bg-white shadow-md flex items-center justify-center hover:scale-105 active:scale-95 transition-transform border border-[#e8e0d4]">
              <svg viewBox="0 0 24 24" className="w-7 h-7">
                <path fill="#000" d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm3.5 14.5c-.83 0-1.5-.67-1.5-1.5h-4c0 .83-.67 1.5-1.5 1.5S7 15.83 7 15c0-.62.38-1.15.92-1.38-.08-.17-.15-.35-.22-.52-.5-1.25-.7-2.6-.7-3.6 0-2.5 2.24-4.5 5-4.5s5 2 5 4.5c0 1-.2 2.35-.7 3.6-.07.17-.14.35-.22.52.54.23.92.76.92 1.38 0 .83-.67 1.5-1.5 1.5z"/>
              </svg>
            </button>
            {/* WeChat */}
            <button className="w-12 h-12 rounded-full bg-white shadow-md flex items-center justify-center hover:scale-105 active:scale-95 transition-transform border border-[#e8e0d4]">
              <svg viewBox="0 0 24 24" className="w-7 h-7">
                <path fill="#07C160" d="M8.5 11a1 1 0 100-2 1 1 0 000 2zm5 0a1 1 0 100-2 1 1 0 000 2zm-1 4.5a1 1 0 100-2 1 1 0 000 2zm4 0a1 1 0 100-2 1 1 0 000 2zM12 2C6.48 2 2 6.48 2 12c0 2.17.7 4.19 1.88 5.83L2.5 21.5l3.67-1.38A9.96 9.96 0 0012 22c5.52 0 10-4.48 10-10S17.52 2 12 2z"/>
              </svg>
            </button>
            {/* Weibo */}
            <button className="w-12 h-12 rounded-full bg-white shadow-md flex items-center justify-center hover:scale-105 active:scale-95 transition-transform border border-[#e8e0d4]">
              <svg viewBox="0 0 24 24" className="w-7 h-7">
                <path fill="#E6162D" d="M10.5 18.5c-3.59 0-6.5-1.79-6.5-4s2.91-4 6.5-4 6.5 1.79 6.5 4-2.91 4-6.5 4zm7.5-9a1.5 1.5 0 110-3 1.5 1.5 0 010 3zm-1-4.5a1 1 0 110-2 1 1 0 010 2z"/>
              </svg>
            </button>
          </div>
        </div>

        {/* Quote at bottom right */}
        <div className="absolute bottom-24 right-4 text-xs text-[#8b7355] opacity-60 text-right leading-relaxed hidden sm:block">
          愿你的故事<br />被世界温柔以待。
        </div>
      </div>

      {/* Bottom navigation */}
      <div className="bg-[#f8f0e3] border-t-2 border-[#e8dcc8] px-4 py-3">
        <div className="flex justify-around items-center max-w-md mx-auto">
          {bottomNav.map((item) => (
            <button
              key={item.id}
              className="flex flex-col items-center gap-1 text-[#8b7355] hover:text-[#6b5a3e] transition-colors"
            >
              <item.icon className="w-5 h-5" />
              <span className="text-xs">{item.label}</span>
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}
