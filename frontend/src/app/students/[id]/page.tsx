"use client";

import { useEffect, useState } from "react";
import { useRouter, useParams } from "next/navigation";
import StudentForm from "@/components/StudentForm";
import { getStudent, updateStudent } from "@/lib/api";

export default function EditStudentPage() {
  const router = useRouter();
  const params = useParams();
  const studentId = params.id as string;
  
  const [student, setStudent] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!studentId) return;
    loadStudent();
  }, [studentId]);

  const loadStudent = async () => {
    try {
      const res = await getStudent(studentId);
      setStudent(res.student);
    } catch (err: any) {
      setError(err.message || "Failed to load student");
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (data: any) => {
    await updateStudent(studentId, data);
    router.push("/students");
    router.refresh();
  };

  if (loading) return <div className="text-center py-20 text-gray-400">Loading student data...</div>;
  if (error) return <div className="text-center py-20 text-red-400">{error}</div>;

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div className="text-center space-y-2">
        <h1 className="text-3xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-blue-400 to-purple-500">
          Edit Student Profile
        </h1>
        <p className="text-gray-400 font-mono text-sm">ID: {studentId}</p>
      </div>

      <div className="glass-panel rounded-2xl p-6 sm:p-10">
        <StudentForm initialData={student} onSubmit={handleSubmit} submitLabel="Update Profile" />
      </div>
    </div>
  );
}
