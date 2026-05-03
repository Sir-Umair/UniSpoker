"use client";

import { useRouter } from "next/navigation";
import StudentForm from "@/components/StudentForm";
import { createStudent } from "@/lib/api";

export default function NewStudentPage() {
  const router = useRouter();

  const handleSubmit = async (data: any) => {
    await createStudent(data);
    router.push("/students");
    router.refresh();
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div className="text-center space-y-2">
        <h1 className="text-3xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-blue-400 to-purple-500">
          Add New Student
        </h1>
        <p className="text-gray-400">Fill in the candidate's details to register them in the system.</p>
      </div>

      <div className="glass-panel rounded-2xl p-6 sm:p-10">
        <StudentForm onSubmit={handleSubmit} submitLabel="Create Student Profile" />
      </div>
    </div>
  );
}
