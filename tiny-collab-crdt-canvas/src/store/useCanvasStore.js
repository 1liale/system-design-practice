import { create } from 'zustand'
import { immer } from 'zustand/middleware/immer'

const createNote = (overrides = {}) => ({
    id: crypto.randomUUID(),
    text: 'New Note',
    x: 40,
    y: 40,
    ...overrides
})

const useCanvasStore = create((set, get) => ({
    notes: [],
    selectedNoteId: null,

    addNote: (overrides = {}) => {
        const newNote = createNote(overrides);

        set((state) => {
            state.notes.push(newNote);
            state.selectedNoteId = newNote.id;
        })
    },

    selectNote: (noteId) => {
        set((state) => {
            state.selectedNoteId = noteId;
        })
    },

    clearSelection: () => {
        set((state) => {
            state.selectedNoteId = null;
        })
    },

    removeNote: (noteId) => {
        set((state) => {
            state.notes = state.notes.filter((note) => note.id !== noteId);

            if (state.selectedNoteId === noteId) {
                state.selectedNoteId = null;
            }
        })
    },

    updateNote: (noteId, text) => {
        set((state) => {
            const note = state.notes.find((note) => note.id === noteId);
            if (note) {
                note.text = text;
            }
        })
    },

    moveNote: (noteId, nextPos) => {
        set((state) => {
            const note = state.notes.find((note) => note.id === noteId);
            if (note) {
                note.x = nextPos.x;
                note.y = nextPos.y;
            }
        })
    },

    getSelectedNote: () => {
        const state = get();
        return (
            state.notes.find((note) => note.id === state.selectedNoteId) || null
        )
    },
}));