import "./App.css";
import { useState } from "react";

const Header = () => {
  return (
    <header className="bg-blue-300/50 p-4 rounded-md">
      <h1 className="text-2xl font-bold">
        Tiny Canvas Collab App with CRDT - Minimal AI assist challenge
      </h1>
      <p className="text-md text-slate-500">
        A simplified multi-user canvas app built from scratch
      </p>
    </header>
  );
};

const MainGrid = () => {
  const ToolBar = () => {
    return (
      <aside className="col-span-2 border-2 border-blue-300/70 rounded-md p-2 shadow-sm bg-white">
        <div className="flex flex-col justify-between gap-2 h-full">
          <div>
            <h2 className="text-lg font-bold">Tool Bar</h2>
            <span className="text-sm text-slate-500">
              Tools for drawing on the canvas
            </span>
          </div>
          <button className="w-full bg-blue-500 text-white p-2 rounded-md hover:bg-blue-600 hover:cursor-pointer">
            Draw
          </button>
        </div>
      </aside>
    );
  };

  const Canvas = () => {
    return (
      <section className="col-span-7 border-2 border-blue-300/70 rounded-md p-2 shadow-sm bg-white">
        <h2 className="text-lg font-bold">Canvas</h2>
      </section>
    );
  };

  const SidePanel = () => {
    const [activeTab, setActiveTab] = useState("connections");


    const Tabs = () => {
      return (
        <div className="mb-2 flex gap-2 border-b-2 border-blue-300/70">
          <button
            type="button"
            onClick={() => setActiveTab("connections")}
            className={`w-full rounded-t-md p-2 hover:cursor-pointer ${
              activeTab === "connections"
                ? "bg-blue-200 text-blue-500 hover:bg-blue-200"
                : "bg-blue-200/30 text-blue-500"
            }`}
          >
            Connections
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("operation-logs")}
            className={`w-full rounded-t-md p-2 hover:cursor-pointer ${
              activeTab === "operation-logs"
                ? "bg-blue-200 text-blue-500 hover:bg-blue-200"
                : "bg-blue-200/30 text-blue-500"
            }`}
          >
            Op Logs
          </button>
        </div>
      );
    };
    const PeerPanel = () => {
      return <>Peer Panel</>;
    };
    const OperationLogs = () => {
      return <>Operation Logs</>;
    };

    return (
      <aside className="col-span-3 border-2 border-blue-300/70 rounded-md p-2 shadow-sm bg-white">
        <h2 className="text-lg font-bold">Side Panel</h2>
        
        <Tabs />
        {activeTab === "connections" && <PeerPanel />}
        {activeTab === "operation-logs" && <OperationLogs />}
      </aside>
    );
  };

  return (
    <>
      <h2 className="text-lg font-bold">
        Handcrafted by a human dev for humans
      </h2>
      <main className="min-h-[75vh] grid grid-cols-12 gap-4 ring-2 ring-blue-300 rounded-md p-3 shadow-sm">
        <ToolBar />
        <Canvas />
        <SidePanel />
      </main>
    </>
  );
};

function App() {
  return (
    <div className="root-wrapper min-h-screen bg-cyan-100/90 p-6">
      <div className="mx-auto max-w-7xl space-y-6">
        <Header />
        <MainGrid />
      </div>
    </div>
  );
}

export default App;
