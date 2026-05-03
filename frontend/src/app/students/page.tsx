"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { getStudents, deleteStudent } from "@/lib/api";

export default function StudentsPage() {
  const [students, setStudents] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    loadStudents();
  }, []);

  const loadStudents = async () => {
    try {
      setLoading(true);
      const res = await getStudents();
      setStudents(res.students || []);
    } catch (err: any) {
      setError(err.message || "Failed to load students");
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm("Are you sure you want to delete this student?")) return;
    try {
      await deleteStudent(id);
      loadStudents();
    } catch (err: any) {
      alert(err.message || "Failed to delete student");
    }
  };

  if (loading) return <div className="text-center py-20 text-gray-400">Loading directory...</div>;
  if (error) return <div className="text-center py-20 text-red-400">{error}</div>;

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <h1 className="text-3xl font-bold">Student Directory</h1>
        <Link href="/students/new" className="btn-primary px-4 py-2 rounded-lg font-medium shadow-lg">
          + Add Student
        </Link>
      </div>

      <div className="glass-panel rounded-xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-[var(--surface-border)] bg-white/5">
                <th className="p-4 font-semibold text-gray-300">ID / Name</th>
                <th className="p-4 font-semibold text-gray-300">Email</th>
                <th className="p-4 font-semibold text-gray-300">GPA</th>
                <th className="p-4 font-semibold text-gray-300 text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {students.length === 0 ? (
                <tr>
                  <td colSpan={4} className="p-8 text-center text-gray-400">No students found.</td>
                </tr>
              ) : (
                students.map((student) => (
                  <tr key={student._id || student.id} className="border-b border-[var(--surface-border)] hover:bg-white/5 transition-colors">
                    <td className="p-4">
                      <div className="font-medium text-white">{student.name}</div>
                      <div className="text-sm text-gray-500 font-mono">{student._id || student.id}</div>
                    </td>
                    <td className="p-4 text-gray-300">{student.email || "—"}</td>
                    <td className="p-4 text-gray-300">
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-500/10 text-blue-400 border border-blue-500/20">
                        {student.gpa || "N/A"}
                      </span>
                    </td>
                    <td className="p-4 text-right space-x-3">
                      <Link href={`/students/${student._id || student.id}`} className="text-blue-400 hover:text-blue-300 text-sm font-medium">
                        Edit
                      </Link>
                      <button onClick={() => handleDelete(student._id || student.id)} className="text-red-400 hover:text-red-300 text-sm font-medium">
                        Delete
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
