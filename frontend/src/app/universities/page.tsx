"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { getUniversities, updateUniversity, deleteUniversity } from "@/lib/api";

export default function UniversitiesAdminPage() {
  const [universities, setUniversities] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editForm, setEditForm] = useState<any>(null);

  const fetchUniversities = async () => {
    try {
      setLoading(true);
      const res = await getUniversities();
      setUniversities(res.data || []);
    } catch (err: any) {
      setError(err.message || "Failed to load universities");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchUniversities();
  }, []);

  const handleDelete = async (id: string) => {
    if (!confirm("Are you sure you want to delete this university data?")) return;
    try {
      await deleteUniversity(id);
      setUniversities(universities.filter((u) => (u._id || u.name) !== id));
    } catch (err: any) {
      alert("Delete failed: " + err.message);
    }
  };

  const startEditing = (uni: any) => {
    setEditingId(uni._id || uni.name);
    setEditForm({
      name: uni.name,
      location: uni.location || "",
      fees: uni.fees || "",
      admission_requirements: {
        gpa: uni.admission_requirements?.gpa || "",
        sat: uni.admission_requirements?.sat || "",
        act: uni.admission_requirements?.act || "",
        notes: uni.admission_requirements?.notes || "",
      }
    });
  };

  const handleEditChange = (field: string, value: string) => {
    if (field.startsWith("req.")) {
      const key = field.split(".")[1];
      setEditForm((prev: any) => ({
        ...prev,
        admission_requirements: { ...prev.admission_requirements, [key]: value }
      }));
    } else {
      setEditForm((prev: any) => ({ ...prev, [field]: value }));
    }
  };

  const saveEdit = async () => {
    if (!editingId) return;
    try {
      await updateUniversity(editingId, editForm);
      setEditingId(null);
      fetchUniversities();
    } catch (err: any) {
      alert("Update failed: " + err.message);
    }
  };

  return (
    <div className="space-y-8 animate-in fade-in duration-500">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-blue-400 to-indigo-500">
            University Admin (RAG Data)
          </h1>
          <p className="text-gray-400 mt-1">Manage and manually edit scraped university knowledge.</p>
        </div>
        <Link href="/" className="px-6 py-2 rounded-xl bg-gray-800 text-gray-300 font-medium hover:bg-gray-700 transition-colors shadow-lg">
          Back to Dashboard
        </Link>
      </div>

      {error && (
        <div className="p-4 bg-red-500/10 border border-red-500/20 text-red-400 rounded-xl">
          {error}
        </div>
      )}

      {loading ? (
        <div className="glass-panel p-12 text-center rounded-2xl">
          <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-blue-500 mx-auto"></div>
          <p className="mt-4 text-gray-400">Loading university data...</p>
        </div>
      ) : universities.length === 0 ? (
        <div className="glass-panel p-12 text-center rounded-2xl">
          <div className="text-4xl mb-4">🏛️</div>
          <h3 className="text-xl font-semibold text-gray-200 mb-2">No University Data Found</h3>
          <p className="text-gray-400 max-w-md mx-auto mb-6">
            The RAG database is empty. Go to the Agent Dashboard and trigger a web scrape to populate data.
          </p>
        </div>
      ) : (
        <div className="grid gap-6">
          {universities.map((uni) => {
            const uid = uni._id || uni.name;
            const isEditing = editingId === uid;

            return (
              <div key={uid} className="glass-panel p-6 rounded-2xl border border-[var(--surface-border)] hover:border-blue-500/30 transition-colors">
                {isEditing ? (
                  <div className="space-y-4">
                    <h3 className="text-lg font-bold text-blue-400">Editing {uni.name}</h3>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      <div className="space-y-1">
                        <label className="text-xs text-gray-400 uppercase tracking-wider">Name</label>
                        <input type="text" value={editForm.name} onChange={e => handleEditChange("name", e.target.value)} className="w-full px-4 py-2 rounded-lg input-glass text-sm" />
                      </div>
                      <div className="space-y-1">
                        <label className="text-xs text-gray-400 uppercase tracking-wider">Location</label>
                        <input type="text" value={editForm.location} onChange={e => handleEditChange("location", e.target.value)} className="w-full px-4 py-2 rounded-lg input-glass text-sm" />
                      </div>
                      <div className="space-y-1">
                        <label className="text-xs text-gray-400 uppercase tracking-wider">Fees</label>
                        <input type="text" value={editForm.fees} onChange={e => handleEditChange("fees", e.target.value)} className="w-full px-4 py-2 rounded-lg input-glass text-sm" />
                      </div>
                      <div className="space-y-1">
                        <label className="text-xs text-gray-400 uppercase tracking-wider">GPA Req</label>
                        <input type="text" value={editForm.admission_requirements.gpa} onChange={e => handleEditChange("req.gpa", e.target.value)} className="w-full px-4 py-2 rounded-lg input-glass text-sm" />
                      </div>
                      <div className="space-y-1">
                        <label className="text-xs text-gray-400 uppercase tracking-wider">SAT Req</label>
                        <input type="text" value={editForm.admission_requirements.sat} onChange={e => handleEditChange("req.sat", e.target.value)} className="w-full px-4 py-2 rounded-lg input-glass text-sm" />
                      </div>
                      <div className="space-y-1">
                        <label className="text-xs text-gray-400 uppercase tracking-wider">ACT Req</label>
                        <input type="text" value={editForm.admission_requirements.act} onChange={e => handleEditChange("req.act", e.target.value)} className="w-full px-4 py-2 rounded-lg input-glass text-sm" />
                      </div>
                      <div className="space-y-1 md:col-span-2">
                        <label className="text-xs text-gray-400 uppercase tracking-wider">Notes</label>
                        <textarea rows={3} value={editForm.admission_requirements.notes} onChange={e => handleEditChange("req.notes", e.target.value)} className="w-full px-4 py-2 rounded-lg input-glass text-sm resize-none" />
                      </div>
                    </div>
                    <div className="flex gap-2 justify-end pt-2 border-t border-[var(--surface-border)]">
                      <button onClick={() => setEditingId(null)} className="px-4 py-2 rounded-lg text-sm bg-gray-800 hover:bg-gray-700 transition-colors">Cancel</button>
                      <button onClick={saveEdit} className="px-4 py-2 rounded-lg text-sm btn-primary">Save Changes</button>
                    </div>
                  </div>
                ) : (
                  <div className="space-y-4">
                    <div className="flex justify-between items-start">
                      <h3 className="text-xl font-bold text-white">{uni.name}</h3>
                      <div className="flex gap-2 opacity-50 hover:opacity-100 transition-opacity">
                        <button onClick={() => startEditing(uni)} className="px-3 py-1 rounded bg-blue-500/20 text-blue-400 hover:bg-blue-500/40 text-sm transition-colors">Edit</button>
                        <button onClick={() => handleDelete(uid)} className="px-3 py-1 rounded bg-red-500/20 text-red-400 hover:bg-red-500/40 text-sm transition-colors">Delete</button>
                      </div>
                    </div>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm text-gray-300">
                      <div><span className="text-gray-500 w-20 inline-block">Location:</span> {uni.location || "N/A"}</div>
                      <div><span className="text-gray-500 w-20 inline-block">Fees:</span> {uni.fees || "N/A"}</div>
                      <div><span className="text-gray-500 w-20 inline-block">GPA:</span> {uni.admission_requirements?.gpa || "N/A"}</div>
                      <div><span className="text-gray-500 w-20 inline-block">SAT:</span> {uni.admission_requirements?.sat || "N/A"}</div>
                    </div>
                    {uni.admission_requirements?.notes && (
                      <div className="text-sm bg-black/20 p-3 rounded-lg text-gray-400 italic">
                        {uni.admission_requirements.notes}
                      </div>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
