import Link from "next/link";

export default function Home() {
  return (
    <div className="space-y-8">
      <div className="text-center space-y-4">
        <h1 className="text-5xl font-extrabold tracking-tight sm:text-6xl text-transparent bg-clip-text bg-gradient-to-br from-blue-400 to-purple-500">
          Welcome to UniAgent
        </h1>
        <p className="text-xl text-gray-300 max-w-2xl mx-auto">
          The all-in-one AI platform to manage your university admissions data, query requirements with vector search, and scrape real-world university sites.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 pt-8">
        {/* Card 1: Students */}
        <Link href="/students" className="block group">
          <div className="glass-panel rounded-2xl p-6 h-full flex flex-col items-center text-center transition-all duration-300 hover:bg-[rgba(59,130,246,0.1)] hover:border-blue-500 hover:shadow-[0_0_20px_rgba(59,130,246,0.3)]">
            <div className="w-16 h-16 bg-blue-500/20 rounded-full flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
              <svg className="w-8 h-8 text-blue-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197M13 7a4 4 0 11-8 0 4 4 0 018 0z" />
              </svg>
            </div>
            <h2 className="text-2xl font-semibold mb-2">Student Directory</h2>
            <p className="text-gray-400 flex-1">
              Manage your student profiles, update application statuses, and add new candidates seamlessly.
            </p>
            <div className="mt-4 text-blue-400 font-medium opacity-0 group-hover:opacity-100 transition-opacity">
              View Students &rarr;
            </div>
          </div>
        </Link>

        {/* Card 2: Ask Agent */}
        <Link href="/query" className="block group">
          <div className="glass-panel rounded-2xl p-6 h-full flex flex-col items-center text-center transition-all duration-300 hover:bg-[rgba(147,51,234,0.1)] hover:border-purple-500 hover:shadow-[0_0_20px_rgba(147,51,234,0.3)]">
            <div className="w-16 h-16 bg-purple-500/20 rounded-full flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
              <svg className="w-8 h-8 text-purple-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z" />
              </svg>
            </div>
            <h2 className="text-2xl font-semibold mb-2">Ask the Agent</h2>
            <p className="text-gray-400 flex-1">
              Interact with our RAG system. Ask specific admission questions and get immediate, context-aware answers.
            </p>
            <div className="mt-4 text-purple-400 font-medium opacity-0 group-hover:opacity-100 transition-opacity">
              Start Chat &rarr;
            </div>
          </div>
        </Link>

        {/* Card 3: Scraper */}
        <Link href="/query" className="block group">
          <div className="glass-panel rounded-2xl p-6 h-full flex flex-col items-center text-center transition-all duration-300 hover:bg-[rgba(16,185,129,0.1)] hover:border-emerald-500 hover:shadow-[0_0_20px_rgba(16,185,129,0.3)]">
            <div className="w-16 h-16 bg-emerald-500/20 rounded-full flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
              <svg className="w-8 h-8 text-emerald-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z" />
              </svg>
            </div>
            <h2 className="text-2xl font-semibold mb-2">Live Scraper</h2>
            <p className="text-gray-400 flex-1">
              Missing university data? Trigger the Apify scraper directly from your queries to update the database in real time.
            </p>
            <div className="mt-4 text-emerald-400 font-medium opacity-0 group-hover:opacity-100 transition-opacity">
              Scrape Now &rarr;
            </div>
          </div>
        </Link>
        {/* Card 4: University Admin */}
        <Link href="/universities" className="block group">
          <div className="glass-panel rounded-2xl p-6 h-full flex flex-col items-center text-center transition-all duration-300 hover:bg-[rgba(245,158,11,0.1)] hover:border-amber-500 hover:shadow-[0_0_20px_rgba(245,158,11,0.3)]">
            <div className="w-16 h-16 bg-amber-500/20 rounded-full flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
              <svg className="w-8 h-8 text-amber-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4" />
              </svg>
            </div>
            <h2 className="text-2xl font-semibold mb-2">Manage Universities</h2>
            <p className="text-gray-400 flex-1">
              Administer your scraped RAG data. Review, edit, and manually correct university admission requirements.
            </p>
            <div className="mt-4 text-amber-400 font-medium opacity-0 group-hover:opacity-100 transition-opacity">
              Open Admin &rarr;
            </div>
          </div>
        </Link>
      </div>
    </div>
  );
}
