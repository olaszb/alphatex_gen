import Player from './components/Player.jsx'

export default function App() {
	

	return (
		<div className="w-screen h-screen bg-linear-to-bl from-black to-rose-600 flex flex-col gap-4 items-center justify-center">
			<h1 className="text-3xl font-bold text-white">
				Metal Guitar Tab Generator
			</h1>
			
			<div id="tab-scroll" className="w-[80%] h-[70%] bg-white rounded-xl p-4 overflow-y-auto shadow-xl ">
				<Player />
			</div>
		</div>
	);
}