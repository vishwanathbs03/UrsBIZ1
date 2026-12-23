function paise(raw: string): bigint | null {
  if (!/^[0-9]{1,15}(\.[0-9]{1,2})?$/.test(raw) || raw !== raw.trim()) return null;
  const [whole, fraction = ""] = raw.split(".");
  return BigInt(whole) * 100n + BigInt(fraction.padEnd(2, "0"));
}

export function amountIssue(raw: string, allocated?: string): string | null {
  const value = paise(raw);
  if (value === null) return "Use rupees with up to two decimal places and no separators.";
  if (value === 0n) return "Enter at least ₹0.01.";
  if (allocated !== undefined) {
    const maximum = paise(allocated);
    if (maximum === null) return "Refresh the allocation before proposing a correction.";
    if (value > maximum) return `Enter ₹${allocated} or less for this allocation.`;
  }
  return null;
}

const publicReasons = new Set([
  "There is already an open review for this allocation.",
  "The proposal is no longer current.",
  "Resolve earlier reviews first.",
  "The review changed. Refresh before submitting.",
  "Business changed. Refresh the workspace.",
  "Only the requester can withdraw.",
  "A different reviewer is required.",
  "Use a single line of text.",
  "Enter an amount within the full allocation.",
  "Open request unavailable.",
]);

export function reviewError(status?: number, detail?: unknown): string {
  if (status !== undefined && [403, 404, 409, 422].includes(status)
      && typeof detail === "string" && publicReasons.has(detail)) return detail;
  switch (status) {
    case 401: return "Sign in again and reopen the inbox.";
    case 403: return "Your account cannot perform this review action.";
    case 404: return "Refresh the inbox to see the available requests.";
    case 409: return "The business, allocation or review has changed. Check the refreshed inbox.";
    case 422: return "Check the selected allocation, correction amount and review note.";
    default: return "Could not confirm whether the review was saved. Refresh the inbox before trying again.";
  }
}

const kannadaFeedback: Record<string, string> = {
  "Use rupees with up to two decimal places and no separators.": "ಮೊತ್ತವನ್ನು ರೂಪಾಯಿಗಳಲ್ಲಿ ನಮೂದಿಸಿ. ಕಾಮಾ ಬಳಸಬೇಡಿ. ಎರಡು ದಶಮಾಂಶ ಸ್ಥಾನಗಳವರೆಗೆ ನಮೂದಿಸಬಹುದು.",
  "Enter at least ₹0.01.": "ಕನಿಷ್ಠ ₹0.01 ನಮೂದಿಸಿ.",
  "Refresh the allocation before proposing a correction.": "ತಿದ್ದುಪಡಿ ಸಲ್ಲಿಸುವ ಮೊದಲು ಹಂಚಿಕೆಯ ವಿವರಗಳನ್ನು ನವೀಕರಿಸಿ.",
  "Review recorded. Balances are unchanged.": "ಪರಿಶೀಲನೆ ದಾಖಲಾಗಿದೆ. ಬಾಕಿ ಮೊತ್ತ ಬದಲಾಗಿಲ್ಲ.",
  "There is already an open review for this allocation.": "ಈ ಹಂಚಿಕೆಗೆ ಈಗಾಗಲೇ ಪರಿಶೀಲನಾ ವಿನಂತಿ ಇದೆ.",
  "The proposal is no longer current.": "ಈ ವಿನಂತಿಯ ವಿವರಗಳು ಬದಲಾಗಿವೆ. ಹೊಸ ವಿವರಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.",
  "Resolve earlier reviews first.": "ಮೊದಲು ಹಿಂದಿನ ವಿನಂತಿಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.",
  "The review changed. Refresh before submitting.": "ಪರಿಶೀಲನೆಯ ವಿವರಗಳು ಬದಲಾಗಿವೆ. ಸಲ್ಲಿಸುವ ಮೊದಲು ನವೀಕರಿಸಿ.",
  "Business changed. Refresh the workspace.": "ಆಯ್ದ ವ್ಯಾಪಾರ ಬದಲಾಗಿದೆ. ಪುಟವನ್ನು ನವೀಕರಿಸಿ.",
  "Only the requester can withdraw.": "ವಿನಂತಿ ಸಲ್ಲಿಸಿದವರು ಮಾತ್ರ ಅದನ್ನು ಹಿಂಪಡೆಯಬಹುದು.",
  "A different reviewer is required.": "ಇನ್ನೊಬ್ಬ ಪರಿಶೀಲಕರು ಅಗತ್ಯ.",
  "Use a single line of text.": "ಟಿಪ್ಪಣಿಯನ್ನು ಒಂದೇ ಸಾಲಿನಲ್ಲಿ ಬರೆಯಿರಿ.",
  "Enter an amount within the full allocation.": "ಹಂಚಿಕೆಯ ಮೊತ್ತವನ್ನು ಮೀರದ ಮೊತ್ತ ನಮೂದಿಸಿ.",
  "Open request unavailable.": "ಬಾಕಿ ವಿನಂತಿ ಲಭ್ಯವಿಲ್ಲ.",
  "Sign in again and reopen the inbox.": "ಮತ್ತೊಮ್ಮೆ ಪ್ರವೇಶಿಸಿ ವಿನಂತಿಗಳ ಪುಟ ತೆರೆಯಿರಿ.",
  "Your account cannot perform this review action.": "ಈ ಪರಿಶೀಲನೆ ಮಾಡಲು ನಿಮ್ಮ ಖಾತೆಗೆ ಅನುಮತಿ ಇಲ್ಲ.",
  "Refresh the inbox to see the available requests.": "ಲಭ್ಯವಿರುವ ವಿನಂತಿಗಳನ್ನು ನೋಡಲು ಪುಟವನ್ನು ನವೀಕರಿಸಿ.",
  "The business, allocation or review has changed. Check the refreshed inbox.": "ವ್ಯಾಪಾರ, ಹಂಚಿಕೆ ಅಥವಾ ಪರಿಶೀಲನೆ ಬದಲಾಗಿದೆ. ನವೀಕರಿಸಿದ ವಿವರಗಳನ್ನು ನೋಡಿ.",
  "Check the selected allocation, correction amount and review note.": "ಆಯ್ದ ಹಂಚಿಕೆ, ತಿದ್ದುಪಡಿ ಮೊತ್ತ ಮತ್ತು ಟಿಪ್ಪಣಿ ಪರಿಶೀಲಿಸಿ.",
  "Could not confirm whether the review was saved. Refresh the inbox before trying again.": "ಪರಿಶೀಲನೆ ದಾಖಲಾಗಿದೆಯೇ ಎಂದು ಖಚಿತಪಡಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸುವ ಮೊದಲು ಪುಟವನ್ನು ನವೀಕರಿಸಿ.",
};

export function feedbackText(message: string, kannada: boolean): string {
  if (!kannada) return message;
  const limit = /^Enter ₹([0-9.]+) or less for this allocation\.$/.exec(message);
  if (limit) return `ಈ ಹಂಚಿಕೆಗೆ ₹${limit[1]} ಅಥವಾ ಕಡಿಮೆ ಮೊತ್ತ ನಮೂದಿಸಿ.`;
  return kannadaFeedback[message] ?? message;
}
