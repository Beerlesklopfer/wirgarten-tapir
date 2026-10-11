import { useState } from "react";
import { v4 as uuidv4 } from "uuid";
import { ToastData } from "../../types/ToastData.ts";
import { addToast } from "../../utils/addToast.ts";
import { handleRequestError } from "../../utils/handleRequestError.ts";

/** Toast state plus the two helpers every farming page needs. */
export function useFarmingToasts() {
  const [toastDatas, setToastDatas] = useState<ToastData[]>([]);

  function showError(error: unknown, message: string) {
    void handleRequestError(error, message, setToastDatas);
  }

  function showSuccess(title: string, message?: string) {
    addToast(
      { title, message, variant: "success", id: uuidv4() },
      setToastDatas,
    );
  }

  return { toastDatas, setToastDatas, showError, showSuccess };
}
