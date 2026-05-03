"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { getUniversities } from "@/lib/api";

export default function StudentForm({ initialData, onSubmit, submitLabel = "Save" }: { initialData?: any, onSubmit: (data: any) => Promise<void>, submitLabel?: string }) {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [availableUnis, setAvailableUnis] = useState<any[]>([]);

  const initialFormData = {
    name: initialData?.name || "",
    email: initialData?.email || "",
    gpa: initialData?.gpa || "",
    major_interest: initialData?.major_interest || "",
    sat_score: initialData?.sat_score || "",
    preferred_universities: initialData?.preferred_universities || [],
  };

  const [formData, setFormData] = useState(initialFormData);

  useEffect(() => {
    getUniversities().then(res => setAvailableUnis(res.data || [])).catch(console.error);
  }, []);

  const isDirty = JSON.stringify(formData) !== JSON.stringify(initialFormData);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
  };

  const toggleUni = (name: string) => {
    setFormData(prev => {
      const current = prev.preferred_universities;
      const updated = current.includes(name) 
        ? current.filter((u: string) => u !== name) 
        : [...current, name];
      return { ...prev, preferred_universities: updated };
    });
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const payload: any = {
        name: formData.name,
        email: formData.email,
        gpa: parseFloat(formData.gpa as string) || 0,
        major_interest: formData.major_interest,
        preferred_universities: formData.preferred_universities
      };
      
      if (formData.sat_score) {
        payload.sat_score = parseInt(formData.sat_score as string) || 0;
      }

      await onSubmit(payload);
    } catch (err: any) {
      setError(err.message || "An error occurred");
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      {error && <div className="p-4 bg-red-500/20 text-red-300 rounded-lg border border-red-500/30">{error}</div>}
      
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="space-y-2">
          <label className="text-sm font-medium text-gray-300">Full Name</label>
          <input required type="text" name="name" value={formData.name} onChange={handleChange} className="w-full px-4 py-2 rounded-lg input-glass" />
        </div>
        <div className="space-y-2">
          <label className="text-sm font-medium text-gray-300">Email Address</label>
          <input required type="email" name="email" value={formData.email} onChange={handleChange} className="w-full px-4 py-2 rounded-lg input-glass" />
        </div>
      </div>

      <div className="p-6 rounded-xl border border-[var(--surface-border)] bg-black/20 space-y-4">
        <h3 className="text-lg font-semibold border-b border-[var(--surface-border)] pb-2 mb-4">Academic Record</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="space-y-2">
            <label className="text-sm font-medium text-gray-300">GPA</label>
            <input required type="number" step="0.01" name="gpa" value={formData.gpa} onChange={handleChange} className="w-full px-4 py-2 rounded-lg input-glass" />
          </div>
          <div className="space-y-2">
            <label className="text-sm font-medium text-gray-300">SAT Score (Optional)</label>
            <input type="number" name="sat_score" value={formData.sat_score} onChange={handleChange} className="w-full px-4 py-2 rounded-lg input-glass" />
          </div>
          <div className="space-y-2">
            <label className="text-sm font-medium text-gray-300">Major Interest</label>
            <input required type="text" name="major_interest" value={formData.major_interest} onChange={handleChange} className="w-full px-4 py-2 rounded-lg input-glass" />
          </div>
        </div>
      </div>

      <div className="p-6 rounded-xl border border-[var(--surface-border)] bg-black/20 space-y-4">
        <h3 className="text-lg font-semibold border-b border-[var(--surface-border)] pb-2 mb-4">Preferences</h3>
        <div className="space-y-3">
          <label className="text-sm font-medium text-gray-300">Preferred Universities (Select from RAG Data)</label>
          <div className="flex flex-wrap gap-2 min-h-[40px] p-3 rounded-lg bg-black/40 border border-white/5">
            {availableUnis.length === 0 && <span className="text-gray-500 text-xs italic">No universities in RAG yet. Scrape some first!</span>}
            {availableUnis.map(uni => (
              <button
                key={uni.name}
                type="button"
                onClick={() => toggleUni(uni.name)}
                className={`px-3 py-1 rounded-full text-xs font-medium transition-all ${
                  formData.preferred_universities.includes(uni.name)
                    ? "bg-blue-500 text-white shadow-lg shadow-blue-500/20"
                    : "bg-white/5 text-gray-400 hover:bg-white/10"
                }`}
              >
                {uni.name}
              </button>
            ))}
          </div>
          <p className="text-[10px] text-gray-500 italic">Only universities stored in the RAG are shown here.</p>
        </div>
      </div>

      <div className="flex gap-4 justify-end pt-4">
        <button type="button" onClick={() => router.back()} className="px-6 py-2 rounded-lg font-medium bg-gray-800 text-gray-300 hover:bg-gray-700 transition-colors">
          Cancel
        </button>
        <button 
          type="submit" 
          disabled={loading || !isDirty} 
          className="btn-primary px-6 py-2 rounded-lg font-medium shadow-lg disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {loading ? "Saving..." : submitLabel}
        </button>
      </div>
    </form>
  );
}
